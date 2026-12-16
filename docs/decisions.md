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
- The dashboard reads only# Architecture Decisions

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
- **Cycle:** a test run with 14 days raised pattern recall from 22.9 % to 24.7 % (about 5 of 271 pattern accounts) for 477 more flagged accounts, and the curve is flat after 11 days, since the data covers only 18 days. 7 days is kept because the gain is small and because thresholds are set from normal behaviour, not from the labels (decision 012). Choosing the best value on the labels would overfit the rule to this dataset.
- The 14-day run also created a combination with a single account (all three rules, precision 100 %). A minimum group size before a combination can count as High would make the risk levels more robust.
- Catching more laundering is better done with combinations of rules, time windows for how fast money moves, and longer cycles in a graph database than by lowering thresholds.the finished hit rates and levels, never the labels.