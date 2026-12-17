# Architecture

How data moves through the platform, what each layer holds and where the boundaries are. Why each choice was made is in [decisions.md](decisions.md).

## Overview

```mermaid
flowchart TB
    subgraph local["Developer machine"]
        files["data/raw<br/>HI-Small source files"]
        dagster["Dagster<br/>full_rebuild, daily_dbt_build"]
        dashboard["Streamlit dashboard"]
        subgraph docker["Docker Compose"]
            kong["Kong gateway :8000"] --> api["FastAPI :8080"]
        end
    end

    subgraph gcp["GCP project (BigQuery sandbox, EU)"]
        raw[("aml_raw")] --> staging[("aml_staging")] --> warehouse[("aml_warehouse")] --> marts[("aml_marts")]
        sa["dbt-ci service account"]
    end

    subgraph github["GitHub"]
        ci["CI: every pull request"]
        cd["CD: dbt build on main"]
    end

    files -->|load jobs| raw
    dagster -.->|runs| raw
    dagster -.->|dbt build| marts
    marts --> dashboard
    api --> marts
    cd -->|Workload Identity Federation| sa
    sa -->|dbt build| marts
```

## Datasets and layers

All datasets are in the EU region and managed by Terraform (decision 018). dbt builds the tables in them.

| Dataset | Built by | Materialization | Content |
|---|---|---|---|
| `aml_raw` | `ingestion/load_raw.py` | Tables | Exact copy of the source files, every column STRING (decision 005) |
| `aml_staging` | dbt | Views | Typed, trimmed and keyed data |
| `aml_warehouse` | dbt | Tables | Star schema and ground truth |
| `aml_marts` | dbt | Tables | Detection rules, evaluation and the risk view |

### Raw

| Table | Rows | Source |
|---|---:|---|
| `transactions` | 5,078,345 | `HI-Small_Trans.csv` |
| `accounts` | 518,581 | `HI-Small_accounts.csv` |
| `patterns` | 3,209 | `HI-Small_Patterns.txt`, parsed from blocks into one row per transaction |

Each load replaces the table and fails if BigQuery holds a different number of rows than the file (decision 006).

### Staging

| Model | Purpose |
|---|---|
| `stg_transactions` | Parses timestamps and amounts, normalizes bank IDs, adds `transaction_id`, account keys and `is_exact_duplicate` (decisions 009, 010) |
| `stg_accounts` | Normalizes bank IDs, adds `account_key = bank_id\|account_id` and the holder type |
| `stg_patterns` | Types the known laundering attempts |

### Warehouse

![Star schema](images/star_schema.png)

| Model | Grain |
|---|---|
| `fct_transactions` | One row per transaction, clustered by account (decision 011) |
| `dim_accounts` | One row per account |
| `dim_banks` | One row per bank |
| `dim_currency` | One row per currency |
| `dim_payment_format` | One row per payment format |
| `dim_date` | One row per day |
| `dim_laundering_attempts` | One row per known laundering attempt (ground truth) |
| `brg_pattern_transactions` | Bridge between attempts and transactions (ground truth) |

### Marts

| Model | Grain | Purpose |
|---|---|---|
| `rule_fan_out` | Flagged account | Sends to at least 10 different receivers |
| `rule_fan_in` | Flagged account | Receives from at least 10 different senders |
| `rule_cycle_paths` | Cycle path | Directed 2- and 3-hop cycles within 7 days |
| `rule_cycle` | Flagged account | Accounts in at least one cycle |
| `flagged_transactions` | Account, rule, transaction | The transactions behind each flag |
| `account_activity` | Account | Transaction count and hub flag (decision 015) |
| `ground_truth_accounts` | Account | Accounts involved in laundering (labels) |
| `ground_truth_pattern_accounts` | Rule, account | Accounts in attempts of the pattern a rule targets (labels) |
| `rule_evaluation` | Rule | Precision, pattern recall and lift per rule |
| `rule_combination_evaluation` | Rule combination | Hit rate and risk level per combination, hubs excluded (decision 013) |
| `rule_threshold_sensitivity` | Rule, threshold | How results change with other thresholds (decision 014) |
| `mart_account_risk` | Flagged account | The pseudonymized risk view and work list order (decisions 013, 015, 016) |

Thresholds and limits are dbt variables in `transform/dbt_project.yml`.

## Where the labels are allowed

The `is_laundering` label and the patterns file are ground truth. They are used only to evaluate the rules:

- Allowed: `ground_truth_*`, `rule_evaluation`, `rule_combination_evaluation`, `rule_threshold_sensitivity`, and the analyses in `transform/analyses/`.
- Never used: in the detection rules, in `mart_account_risk`'s per-account fields, in the dashboard or in the API.

## Runtime components

| Component | Runs | Reads | Notes |
|---|---|---|---|
| Dagster | Locally, `dagster dev` | Source files, BigQuery | Raw assets plus every dbt model in one graph (decisions 017, 020) |
| GitHub Actions CD | GitHub | BigQuery as `dbt-ci` | `dbt build` on merge to `main` (decision 019) |
| Streamlit dashboard | Locally | `aml_marts`, parts of `aml_warehouse` | Shows only pseudonymized references and masked account numbers; never loads the labels |
| FastAPI | Docker, internal network only | `aml_marts` | Pseudonymized fields only, parameterized queries (decision 021) |
| Kong | Docker, `127.0.0.1:8000` | – | API key, rate limiting, request IDs, Admin API off |

## Trust boundaries

1. **Source to raw:** row counts are checked against the files.
2. **Raw to staging:** every cast and key is tested by dbt (`not_null`, `unique`, `relationships`, accepted values).
3. **Marts to users:** the dashboard and the API show only pseudonymized references and masked account numbers. The API never returns the internal account key, and the dashboard uses it only internally to join data. The salt is secret (decision 016).
4. **GitHub to GCP:** no stored key. Only this repository's `main` branch can act as `dbt-ci`, with least-privilege access (decision 018).
5. **Clients to API:** only through Kong, with a key and a rate limit.
