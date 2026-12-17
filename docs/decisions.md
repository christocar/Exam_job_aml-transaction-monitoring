# Architecture Decisions

This log records key technical decisions, why they were made, and their consequences.

---

## 001 – BigQuery sandbox as the data warehouse

**Date:** 2026-11-17

**Context:** The degree project must use free tiers only. No billing account may be attached.

**Decision:** Use Google BigQuery in sandbox mode (no billing account) in the GCP project `aml-monitoring-christocar`.

**Consequences:**
- No cost risk.
- DML statements (`INSERT`, `UPDATE`, `DELETE`, `MERGE`) are not allowed.
- Tables expire automatically after 60 days, so the full pipeline must be re-runnable from source files.

---

## 002 – Data stored in the EU region

**Date:** 2026-11-17

**Context:** The data is synthetic but handled as if it were real bank data. Swedish banks are subject to GDPR and generally keep customer data within the EU.

**Decision:** All BigQuery datasets are created in the `EU` location.

**Consequences:** Mirrors realistic data residency requirements for a Swedish bank.

---

## 003 – IBM AML dataset, HI-Small variant

**Date:** 2026-11-17

**Context:** The IBM Transactions for Anti Money Laundering dataset comes in six variants (HI/LI × Small/Medium/Large, about 7.6 GB in total).

**Decision:** Use HI-Small (5,078,345 transactions, 518,581 accounts, 370 labelled laundering attempts).

**Consequences:**
- Enough known laundering cases to develop and demonstrate detection rules.
- Fits comfortably within sandbox storage limits and keeps development fast.
- LI-Small (lower, more realistic illicit ratio) is a possible extension for validating the rules.

---

## 004 – BigQuery load jobs instead of dlt for ingestion

**Date:** 2026-11-17

**Context:** dlt was planned as the ingestion tool. A connection test with three rows failed with `403 ... DML queries are not allowed in the free tier`. dlt writes to its internal state tables (`_dlt_version`, `_dlt_loads`, `_dlt_pipeline_state`) using `INSERT`, which the sandbox blocks.

**Decision:** Replace dlt with BigQuery load jobs via the `google-cloud-bigquery` Python library (`ingestion/load_raw.py`).

**Consequences:**
- Load jobs are free and allowed in the sandbox.
- dlt also uses load jobs internally, so the underlying loading mechanism is the same.
- Schema definition, re-runnability and row count validation are implemented explicitly in the script.

---

## 005 – Raw layer stored as STRING only (ELT)

**Date:** 2026-11-17

**Context:** The source data contains bank IDs with leading zeros (e.g. `010`), timestamps in a non-standard format (`2022/09/01 00:20`) and duplicate column names (`Account` twice).

**Decision:** Load all raw columns as `STRING` into the `aml_raw` dataset with explicit, renamed columns (`from_account`, `to_account`). Data types are applied in the dbt staging layer.

**Consequences:**
- The raw layer is an exact, auditable copy of the source.
- Loads cannot fail or silently lose data due to type conversion.
- Type casting and validation become testable in dbt.

---

## 006 – Idempotent full reloads with row count verification

**Date:** 2026-11-17

**Context:** Sandbox tables expire after 60 days, and the pipeline must be safe to re-run.

**Decision:** All raw tables use `WRITE_TRUNCATE`. After each load, the script compares the number of rows in BigQuery with the source file and fails if they differ. The patterns file is parsed strictly and fails on any unexpected format.

**Consequences:**
- The pipeline can be run any number of times with the same result.
- Data loss is detected immediately instead of silently.
- dbt models will use full rebuilds rather than incremental models (which require `MERGE`).

---

## 007 – Local authentication via Application Default Credentials

**Date:** 2026-11-17

**Context:** Local development needs access to BigQuery without risking leaked credentials.

**Decision:** Authenticate locally with `gcloud auth application-default login`. No key files are stored in the repository.

**Consequences:**
- No secrets in the repo.
- CI/CD and orchestration will use a dedicated service account, set up later with Terraform.

---

## 008 – dbt Core v1.12 instead of dbt v2

**Date:** 2026-11-17

**Context:** dbt v2 (Rust-based engine) reached general availability in September 2026 and is now the default for new installations. dbt Core v1 (Python-based) remains supported with security and compatibility patches.

**Decision:** Use dbt Core v1.12 with the `dbt-bigquery` adapter.

**Consequences:**
- Mature, well-documented tooling with broad community knowledge and integrations (e.g. Dagster), which reduces risk within the project timeline.
- Fully open source (Apache 2.0).
- The project is written without deprecation warnings so it can be upgraded to dbt v2 later. The upgrade is listed as a possible extension.

---

## 009 – Exact duplicates are flagged, not removed

**Date:** 2026-11-18

**Context:** The source has no transaction ID. Exploration showed 18 rows (9 pairs) that are identical in every column. All are small ACH and Bitcoin amounts from wallet-like accounts (IDs ending in `1` sending to near-identical IDs ending in `0`), and none are labelled as laundering. The pattern suggests an artefact of the IBM data generator rather than real double bookings.

**Decision:**
- Keep all rows. Add `is_exact_duplicate` to flag them.
- Add a deterministic `transaction_id`: MD5 hash of all columns plus an occurrence number (`-1`, `-2`).

**Consequences:**
- No data is silently lost, in line with banking practice where a removed row could hide an alert.
- Every transaction can be referenced by a stable ID across rebuilds, which alerts and investigations require.
- Downstream models can choose to exclude flagged duplicates explicitly and visibly.
- Uniqueness is verified with a dbt `unique` test.

---

## 010 – Normalized bank IDs and a composite account key

**Date:** 2026-11-21

**Context:** Two findings during staging of the accounts data:
- Account numbers are only unique within a bank. 8 account numbers exist at two different banks, with different owners.
- Bank IDs are written differently in the two source files. Transactions use leading zeros (`010`), accounts do not (`10`). Matching on bank ID as written joined 0 of 5,078,345 transactions to an account. Matching without leading zeros joined all 5,078,345.

**Decision:**
- Normalize bank IDs in the staging layer by casting to integer and back to string. The raw layer keeps the original values (decision 005).
- Identify accounts with a composite key `account_key = bank_id|account_id`. Transactions get `from_account_key` and `to_account_key`.
- Add dbt `relationships` tests so every transaction must reference an existing account.

**Consequences:**
- Transactions and accounts can be joined reliably, with full coverage verified by tests.
- Accounts are never mixed up with another bank's account that has the same number, which could otherwise flag the wrong account holder.
- A bank ID that is not numeric becomes NULL and is caught by the `not_null` test.
- `transaction_id` values changed once, since the hash is computed on the normalized columns. They remain deterministic across rebuilds.

---

## 011 – Fact table clustered, not partitioned, with row count reconciliation

**Date:** 2026-12-15

**Context:** `fct_transactions` was first built partitioned by `date_key`. The build reported success and all 22 column tests passed, but the table contained 0 rows. The BigQuery sandbox expires partitions 60 days after their partition date, and all source transactions are from September 2022, so every partition expired immediately. The column tests passed because tests that look for failing rows cannot fail on an empty table.

**Decision:**
- Do not partition `fct_transactions`. Cluster it by `from_account_key` and `to_account_key` instead, since detection rules search per account rather than per day.
- Add a singular dbt test (`assert_fct_transactions_row_count_matches_staging`) that fails if the fact table and `stg_transactions` have different row counts.

**Consequences:**
- The fact table contains all 5,078,345 transactions, verified by the reconciliation test.
- Clustering still reduces the data read by per-account detection queries.
- An empty or incomplete fact table now fails the build instead of passing silently.
- Partitioning can be added if the project moves to a billing-enabled project without partition expiration.

---

## 012 – Rule-based detection with thresholds set from normal behaviour

**Date:** 2026-12-16

**Context:** The project detects three laundering patterns (FR5): fan-out, fan-in and cycles. Each rule needs a threshold that balances detection against false alerts. Choosing thresholds from the ground truth would overfit the rules to the labels.

**Decision:**
- **Fan-out:** flag accounts that sent money to at least 10 different receivers in the data period. Normal senders: median 1, 99th percentile 11.
- **Fan-in:** flag accounts that received money from at least 10 different senders. Normal receivers: median 2, 99th percentile 9.
- **Cycle:** flag accounts in a 2- or 3-hop cycle completed within 7 days. Transactions between the same two accounts are collapsed into one edge to keep the self-joins affordable.
- Thresholds are dbt variables in `dbt_project.yml`, set at about the 99th percentile of normal accounts, not from the labels.
- Self-transfers and flagged exact duplicates are excluded from all rules.
- Rules are evaluated at account level in `rule_evaluation`, the only model that uses the laundering labels.

**Consequences:**
- Results (base rate of laundering accounts: 1.2 %):

| Rule | Flagged accounts | Precision | Pattern recall | Lift |
|---|---|---|---|---|
| Fan-in | 2,913 | 10.3 % | 51 % (20 of 39) | 8.4 |
| Cycle | 6,239 | 9.6 % | 23 % (62 of 271) | 7.8 |
| Fan-out | 5,256 | 3.2 % | 49 % (21 of 43) | 2.6 |

- Fan-out precision is limited by very high-degree accounts (up to 14,230 receivers), likely large businesses.
- Cycle recall is limited by the 2–3 hop scope, while the source contains cycles of up to 10 hops.
- Thresholds can be changed in one place, which allows a sensitivity analysis with other values.
---

## 013 – Risk levels and priority from measured hit rates per rule combination

**Date:** 2026-12-16

**Context:** The first risk level was rule-based: High when two or more rules agreed, otherwise Medium. With only two levels the work list could not be ordered in a useful way, and it was not known whether two rules really meant a higher hit rate.

**Decision:**
- The laundering labels are read in one model only, `ground_truth_accounts`. Only evaluation models use it, never the detection rules.
- `rule_combination_evaluation` measures precision and lift for each combination of rules that flagged an account.
- The risk level comes from that precision: **High** at 50 % or more, **Medium** at 5 % or more, otherwise **Low**. The limits are dbt variables (`risk_high_min_hit_rate`, `risk_medium_min_hit_rate`).
- `mart_account_risk` gets the combination, its precision as `expected_hit_rate`, the risk level and a `priority_rank`: highest expected hit rate first, then the strongest signal (most counterparties, shortest cycle).

**Consequences:**
- Results (base rate of laundering accounts: 1.2 %):

| Combination | Accounts | Laundering | Precision | Lift | Level |
|---|---|---|---|---|---|
| Fan-out + fan-in | 35 | 31 | 88.6 % | 72.3 | High |
| Fan-out + cycle | 10 | 7 | 70.0 % | 57.1 | High |
| Fan-in | 1,927 | 188 | 9.8 % | 8.0 | Medium |
| Cycle | 5,278 | 508 | 9.6 % | 7.9 | Medium |
| Fan-in + cycle | 951 | 81 | 8.5 % | 6.9 | Medium |
| Fan-out | 5,211 | 130 | 2.5 % | 2.0 | Low |

- Accounts that both spread and collect money (the gather-scatter and scatter-gather patterns) are by far the strongest signal. Fan-in + cycle, which was High under the old rule, hits less often than fan-in alone, so the old levels partly gave the wrong signal.
- The hit rates are measured on the same data they are applied to (in-sample), and the High groups are small (35 and 10 accounts), so their exact values are uncertain. A bank would calibrate on historical investigations and check the result on new data.
- The dashboard reads only the finished hit rates and levels, never the labels.
---

## 014 – Threshold sensitivity analysis: keep today's thresholds

**Date:** 2026-12-16

**Context:** The rules catch 23–51 % of their own known patterns (decision 012). The question was whether lower or other thresholds would catch more laundering at an acceptable cost in false alerts.

**Decision:**
- `rule_threshold_sensitivity` measures precision and pattern recall for every threshold: 3–25 counterparties for fan-out and fan-in, 1 to `cycle_max_days` days for cycles. The pattern accounts were moved to `ground_truth_pattern_accounts`, so the analysis and `rule_evaluation` use the same ground truth.
- The singular test `assert_threshold_sensitivity_matches_rules` checks that the rows at today's thresholds give exactly the same result as the rules.
- Today's thresholds are kept: 10 counterparties and 7 days.

**Consequences:**
- The cost of catching more, measured as extra accounts to review per extra laundering account found:

| Change | Extra accounts | Extra laundering accounts | Cost per extra case |
|---|---|---|---|
| Cycle: 5 → 7 days | +848 | +98 | 1 in 9 |
| Fan-in: 10 → 7 counterparties | +2,483 | +148 | 1 in 17 |
| Fan-out: 10 → 7 counterparties | +10,680 | +167 | 1 in 64 |

- **Fan-in:** 10 is a clear knee. Above it precision stays at 10–12 % while pattern recall falls from 51 % to 3 % at 20. Below it the workload grows fast.
- **Fan-out:** no threshold makes the rule useful on its own. At 25 counterparties precision reaches 30 % but recall is 2 %. The rule is valuable in combination with other rules (decision 013).
- **Cycle:** all 54 cycle attempts in the source complete within 4 days (median 3), so 7 days covers every attempt with margin. This is the reason to keep 7 days: it follows from how long the laundering cycles last, not from which value scored best on the labels (decision 012).
- What limits cycle recall is the number of hops, not the time window. 31 of 54 cycle attempts (57 %) have 4 or more hops, which the 2–3 hop rule cannot find whatever the window:

| Hops in attempt | Attempts | Within 7 days |
|---|---|---|
| 2–3 | 23 | 23 |
| 4–5 | 10 | 10 |
| 6 or more | 21 | 21 |

- A test run with 14 days raised pattern recall from 22.9 % to 24.7 % (about 5 of 271 pattern accounts) for 477 more flagged accounts, with the same precision. Since every laundering cycle completes within 4 days, the extra hits cannot come from the laundering cycles themselves. They most likely come from laundering accounts that also take part in other, longer ordinary cycles, so the gain is partly by chance. Recall still grows up to 7 days because the rule collapses all transactions between two accounts into one edge with its first and last time, which can make a cycle look longer than the attempt.
- The data is synthetic and covers only 18 days. Real cycles may last longer, so a live system would need to test longer windows on its own history.
- The 14-day run also created a combination with a single account (all three rules, precision 100 %). A minimum group size before a combination can count as High would make the risk levels more robust.
- Catching more laundering is better done with combinations of rules, time windows for how fast money moves, and longer cycles (4 or more hops, for example with a graph database) than by lowering thresholds.
---

## 015 – Hub accounts are evaluated and shown separately

**Date:** 2026-12-17

**Context:** An account counts as involved in laundering if at least one of its transactions is labelled as laundering (decision 013). A check of the 45 High accounts showed two very different groups among the 35 fan-out + fan-in accounts: 15 accounts with 6,468 to 169,756 transactions each, of which only about 0.1 % were laundering (about the same share as in the whole dataset), and 20 small accounts where often 30–70 % of the transactions were laundering. An account with that many transactions touches at least one laundering transaction by chance, so the 15 large accounts inflated the hit rate. The largest of them also sends single transfers of up to USD 1.6 billion, which the raw source file confirms: it behaves like a payment hub or clearing account in IBM's simulation, not like an ordinary customer.

**Decision:**
- `account_activity` counts each account's transactions (same filters as the rules) and marks accounts with at least `hub_min_transactions` (1,000) transactions as hubs.
- The limit is set from the distribution of all 422,734 accounts, not from the labels: the median account has 10 transactions, the 99th percentile 116 and the 99.9th percentile 180. Exactly 15 accounts have more than 1,000, and the smallest of them has 6,468, so the limit falls in a wide gap.
- `rule_combination_evaluation` leaves hub accounts out.
- `mart_account_risk` gives hub accounts the level `Hub`, no expected hit rate and the last places in the work list. The dashboard shows them as "Navkonto" with their number of transactions instead of a hit rate.
- This follows how banks work: customers are divided into segments, and large customers and payment processors are monitored with other rules and thresholds than ordinary accounts.

**Consequences:**
- Fan-out + fan-in: 20 accounts, 16 laundering, precision 80.0 % (was 35 accounts, 31 laundering, 88.6 %). The combination is still by far the strongest signal, now measured on accounts where the signal means something.
- Risk levels: High 30 (was 45), Medium 8,156, Low 5,211, Hub 15. The other combinations are unchanged, since they had no hub accounts.
- The rule-level figures in `rule_evaluation` and `rule_threshold_sensitivity` still include hub accounts. They describe each rule on its own, and the hubs are 15 of 13,412 flagged accounts.
- The amount KPI in the account review shows the median instead of the sum, since a few huge transfers dominate the sum for hub accounts.
- Hub accounts would need their own monitoring, for example rules based on changes in their normal volume over time. That is outside the scope of this project.

## 016 – Secret pseudonymization salt with no default

**Date:** 2026-12-17

**Context:** `mart_account_risk` builds the account and holder references as salted SHA-256 hashes. The salt was read from the `DBT_PSEUDONYM_SALT` environment variable with the default `local-dev-salt`. A check on 17 December showed that all 13,412 references matched the default: the variable had never been set, so every build had used a salt that is public in the code. Anyone with the source data could then recompute which account is behind a reference, so the pseudonymization gave no real protection.

**Decision:**
- The salt is 64 random hexadecimal characters from Python's `secrets` module, stored in the gitignored `.env` file in the repository root and kept in a password manager outside the computer. It is never committed or shown in logs or chat.
- `env_var('DBT_PSEUDONYM_SALT')` has no default. If the salt is missing, dbt stops with an error instead of silently building with a public value.
- dbt and `dagster dev` both read `.env` automatically, so manual runs and Dagster runs use the same salt without extra steps.
- CI sets the non-secret value `ci-parse-only` for `dbt parse` only. Parse never connects to BigQuery, so the value is never used to build anything.

**Consequences:**
- The first Dagster run on 17 December rebuilt the tables with the new salt. 0 of 13,412 references match the old default. Hit rates, risk levels and the work list order are unchanged, since only the references changed.
- References in earlier screenshots no longer match the dashboard.
- If the salt is lost, every reference changes at the next build. That is why it is also stored outside the computer.
- The salt is rendered into the compiled SQL in `transform/target/` (gitignored) and into the BigQuery job history. A production setup would keep the salt in a secret manager and use a keyed hash (HMAC) or a dedicated pseudonymization service.
- The data is pseudonymized, not anonymized: whoever holds the salt and the source data can link a reference back to the account, so under GDPR it is still personal data.

## 017 – Dagster orchestrates the dbt pipeline

**Date:** 2026-12-17

**Context:** Until now the pipeline was run by hand with `dbt build`. A monitoring platform in a bank must run on a schedule, with a history of every run and a clear view of which tables depend on which (FR10).

**Decision:**
- Dagster with `dagster-dbt` orchestrates the dbt project. `orchestration/definitions.py` reads the dbt manifest, so every dbt model becomes a Dagster asset and the whole chain from staging to marts is shown as one graph.
- The job `daily_dbt_build` runs `dbt build`, which builds the models and runs the tests in dependency order. A failing test stops the models that depend on it.
- A schedule runs the job every day at 06:00 Europe/Stockholm. Schedules start stopped and are turned on in the UI, so nothing runs against BigQuery by accident.
- CI validates the Dagster definitions after `dbt parse`, so a change that breaks the asset graph fails the pull request.
- Dagster was chosen over Airflow because it is built around data assets, which matches dbt models one to one and gives lineage without extra work, and because it runs locally with one command. A cron job or a scheduled GitHub Action could start `dbt build`, but would give no run history, lineage or per-model status.

**Consequences:**
- The first run from Dagster on 17 December succeeded: 23 models and their tests.
- The raw tables are shown as source assets. Loading them (`ingestion/load_raw.py`) is not part of the Dagster graph, since the sandbox data is a static file loaded once.
- The data in the sandbox does not change, so the schedule shows how the pipeline would run with a live flow rather than processing new data each day.
- Dagster runs locally with `dagster dev`. Run history is kept in a temporary folder that is removed when Dagster stops, since `DAGSTER_HOME` is not set. A production setup would deploy Dagster on a server or Dagster+ with persistent storage, a service account and alerts on failed runs.
- On Windows, Dagster does not capture the raw terminal output per step. dbt's events and logs are still shown in the UI.

## 018 – Terraform manages the GCP infrastructure

**Date:** 2026-12-17

**Context:** The BigQuery datasets had been created by hand and by dbt. Nothing described them in code, so a rebuild depended on remembering settings, and a pipeline in GitHub Actions would need credentials. In a bank, infrastructure is changed through reviewed code, not by hand.

**Decision:**
- Terraform in `infra/terraform/` manages the four datasets (`aml_raw`, `aml_staging`, `aml_warehouse`, `aml_marts`), the APIs the platform needs, the `dbt-ci` service account and Workload Identity Federation for GitHub Actions.
- Versions are pinned: Terraform 1.9 or later and the Google provider `~> 8.0`. `.terraform.lock.hcl` is committed with checksums for Windows, Linux and macOS, and CI installs the provider with `-lockfile=readonly`.
- Project-specific values (`project_id`, `github_repository`) have no default and are validated, so `plan` stops if one is missing or malformed. They live in the gitignored `terraform.tfvars`; `terraform.tfvars.example` is committed.
- The existing datasets were taken over with `import` blocks in a one-time `imports.tf`, which was deleted after the first apply. Without it, the same code creates the datasets from scratch.
- The datasets have `prevent_destroy` and `delete_contents_on_destroy = false`, so Terraform can never delete the platform's data. The sandbox's 60-day expiry is in `ignore_changes`, since the sandbox sets it.
- GitHub Actions logs in without a key file. Workload Identity Federation accepts only OIDC tokens from this repository's `main` branch, and the run then acts as `dbt-ci`. That account can read `aml_raw`, write the three dbt datasets and run query jobs, and nothing else.
- Every change is applied from a saved plan (`plan -out=tfplan`, then `apply tfplan`), and a plan with anything to destroy or replace is stopped and reviewed.
- CI checks formatting and validates the configuration without credentials or state.

**Consequences:**
- The takeover changed only descriptions and labels: 4 imported, 4 changed, 0 destroyed. The identity setup added 14 resources. A plan afterwards shows no changes.
- The first plan ran on a 32-bit Terraform build, which wrapped the 60-day expiry (5,184,000,000 ms) to 889,032,704 ms, about 10 days. Applying with it could have given new tables a 10-day lifetime. Terraform was replaced with the 64-bit build before anything was applied, and the guide requires it.
- The state file is local and gitignored. It is the only record of what Terraform manages, so it must be backed up. A production setup would keep state in a versioned Cloud Storage bucket with locking, which the sandbox does not offer.
- A deleted Workload Identity pool keeps its id for 30 days, so recreating it within that time needs a new id.
- `docs/infrastructure.md` describes setup, the plan and apply routine, and troubleshooting.

## 019 – GitHub Actions builds dbt in BigQuery when main changes

**Date:** 2026-12-17

**Context:** After decision 017, Dagster runs `dbt build` on a schedule, but only on the developer's computer. A merge to `main` changed the code without changing the tables, so the tables could lag behind the code until someone ran a build by hand.

**Decision:**
- `.github/workflows/cd.yml` runs `dbt build` (all models and tests) in BigQuery on every push to `main` that touches `transform/`, the Python dependencies or the workflow itself. A "Run workflow" button allows manual runs, for the first run and rebuilds.
- The run logs in through Workload Identity Federation as `dbt-ci` (decision 018). No key file exists, and only `main` is accepted, so pull requests cannot reach the data.
- The workflow is off until the repository variable `DBT_BUILD_ENABLED` is `true`, the same pattern as the deploy switch in earlier projects.
- `concurrency` allows one build at a time, so two merges in a row cannot write the same tables at once.
- The salt comes from the GitHub secret `DBT_PSEUDONYM_SALT`, with the same value as the local `.env`, so references are identical whether Dagster or GitHub builds.
- dbt's `run_results.json` and `manifest.json` are saved as a run artifact for 30 days, also when the build fails.

**Consequences:**
- The tables follow `main`: every merged dbt change is built and tested in BigQuery within minutes, and a failing test shows as a red run on the commit.
- The salt now exists in two places, `.env` and GitHub secrets. Both must be changed together, or the references will switch between builds.
- Dagster stays for local runs and the daily schedule. Both run the same `dbt build`, so a run from either gives the same tables.
- Pull requests are still checked without credentials (`dbt parse`). A production setup would also build each pull request in a separate dataset before merge, which the sandbox's storage limit makes impractical here.

## 020 – The raw load is part of the Dagster graph

**Date:** 2026-12-17

**Context:** After decision 017, Dagster showed the raw tables only as dbt sources. Loading them was a separate manual step (`ingestion/load_raw.py`), so a full rebuild meant running a script and then starting dbt, in the right order. The BigQuery sandbox deletes tables 60 days after they are created, so a full rebuild is a recurring task, not a one-off.

**Decision:**
- The three raw tables are Dagster assets in the group `raw`, with the same keys as the dbt source `aml_raw` (`aml_raw/transactions`, `aml_raw/accounts`, `aml_raw/patterns`). dagster-dbt links the staging models to them, so the graph runs from the source files to the marts.
- The assets call the functions in `load_raw.py`, which keep the row count check against the source file (decision 006) and now return the verified count. Dagster shows it as `row_count` on each raw asset.
- `load_raw.py` resolves `data/raw` from its own location, so it works by hand and from Dagster. Run by hand, it behaves as before.
- A new job `full_rebuild` selects the raw group and everything downstream: it loads the raw tables and then runs `dbt build`. It is started by hand. The daily schedule still runs only `dbt build`, since the source files do not change.

**Consequences:**
- The first `full_rebuild` on 17 December succeeded in 4 minutes: 26 assets and 196 dbt test checks. `aml_raw/transactions` holds 5,078,345 rows, the full HI-Small file.
- The reload also reset the sandbox's 60-day expiry, so the data now lasts until mid-February.
- The raw load needs the source files in `data/raw` (gitignored), so it runs locally and not in GitHub Actions. The CD workflow (decision 019) builds dbt from the raw tables already in BigQuery.

## 021 – A read-only API behind the Kong gateway

**Date:** 2026-12-17

**Context:** The dashboard serves handlers, but in a bank other systems also need the work list, for example a case management tool that opens an investigation for each high-risk account. Giving such systems direct BigQuery access would spread credentials, expose every column in the marts, including the internal account key with the real account number, and leave no central place to control who calls how often. An API gateway in front of a small API is the standard way to solve this.

**Decision:**
- **FastAPI** (`api/`) serves three read-only endpoints: the work list (`/v1/accounts`, filtered and paged in priority order), one account by its pseudonymized reference (`/v1/accounts/{account_ref}`) and the hit rate per rule combination (`/v1/rule-combinations`).
- Responses are validated against Pydantic models that contain only pseudonymized or masked fields. `account_key`, holder names and the laundering labels are never returned, and a test checks it. All queries are parameterized, and `account_ref` must match `ACC-` and 12 hex characters before any query runs.
- **Kong 3.9** (the open-source image) runs DB-less from `gateway/kong.template.yml`:
  - `key-auth` requires a key in the `apikey` header and removes it before the request reaches the API.
  - `rate-limiting` allows 60 requests a minute per consumer.
  - `correlation-id` adds an `X-Request-ID` to every request and response.
  - The Admin API is turned off, so the configuration only changes through the file in Git.
- **Docker Compose** runs the API, Kong and a one-shot step that writes the API key from `.env` into Kong's configuration. Kong does not support secret references for key-auth credentials, so the key is substituted at startup and never committed.
- Only Kong is published, and only on `127.0.0.1:8000`. The API is reachable only inside the Docker network, so every request passes the gateway.
- The API image installs only the `api` dependency group from `uv.lock` (FastAPI, Uvicorn, the BigQuery client), runs as an unprivileged user and has a health check. The local gcloud login is mounted read-only and never copied into the image.
- The dashboard keeps reading BigQuery directly. It needs many aggregated views that would each need an endpoint, and it already shows only pseudonymized data.

**Consequences:**
- Tested on 17 December: without a key and with a wrong key Kong answers 401; with the key the work list comes back with 30 high-risk accounts and no `account_key`; responses carry `X-Request-ID` and `RateLimit-Remaining`; the API cannot be reached on port 8080 from the host.
- 12 API tests run in CI with an in-memory repository, so they need no BigQuery access. A new CI job validates the compose file and Kong's configuration, builds the image and checks `/health`.
- The gateway runs locally only. The BigQuery sandbox has no billing account, so Cloud Run is not available. A production setup would run Kong and the API in the cloud with TLS, a service account instead of a user login, keys per consumer from a secret manager and access logs shipped to monitoring.
