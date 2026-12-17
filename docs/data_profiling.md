# Data profiling

How the IBM AML HI-Small dataset was explored before and while the pipeline was built, and what was found. The queries are dbt analyses in `transform/analyses/`. They compile like models but never build tables, so the exploration is versioned and can be run again at any time.

Results below are from 17 December 2026.

## How to run

From the repository root (needs gcloud ADC and the salt in `.env`, like any dbt run):

```bash
cd transform
uv run dbt compile --select "path:analyses"
cd ..
for f in transform/target/compiled/aml_transaction_monitoring/analyses/*.sql; do
  echo "=== $(basename "$f")"
  bq query --use_legacy_sql=false --location=EU --format=pretty --max_rows=50 < "$f"
done
```

The queries only read. Together they scan a few GB, a small part of the sandbox's monthly 1 TB.

## 01 – Dataset overview

| Measure | Value |
|---|---|
| Transactions | 5,078,345 |
| Accounts | 518,581 |
| Banks sending money | 30,470 |
| Time span | 2022-09-01 to 2022-09-18 (18 days) |
| Transactions labelled as laundering | 5,177 (0.102 %) |
| Known laundering attempts in the patterns file | 370, with 3,209 transactions |

**Findings:**
- Laundering is rare: about 1 transaction in 1,000. That is why rules are judged by precision and lift against the base rate, not by accuracy.
- The patterns file covers 3,209 of the 5,177 laundering transactions. The other 1,968 (38 %) are labelled as laundering but belong to no named pattern, so pattern recall can never reach every laundering transaction.
- 496,999 accounts send money, but only 305,756 send to another account (query 05). About 191,000 accounts only move money to themselves.

## 02 – Source quality

| Check | Matching rows | Of |
|---|---|---|
| Transactions: bank ID with leading zero | 5,078,345 | 5,078,345 |
| Accounts: bank ID with leading zero | 0 | 518,581 |
| Transactions joined to an account, bank ID as written | 0 | 5,078,345 |
| Transactions joined to an account, leading zeros removed | 5,078,345 | 5,078,345 |
| Accounts: account number used at more than one bank | 8 | 518,581 |
| Transactions: timestamp not in format `YYYY/MM/DD HH:MM` | 0 | 5,078,345 |
| Transactions: amount not numeric | 0 | 5,078,345 |

**Findings:**
- The two files write bank IDs differently: every transaction pads them with zeros (`010`), no account does (`10`). Joined as written, no transaction finds its account. With the zeros removed, all of them do. → **Decision 010:** normalize bank IDs in staging.
- Account numbers are only unique within a bank: 8 numbers exist at two banks. → **Decision 010:** composite key `bank_id|account_id`.
- Timestamps and amounts parse without a single failure, so the casts in staging lose no data.

## 03 – Exact duplicates

| Payment format | Currency | Rows | Smallest amount | Largest amount | Laundering |
|---|---|---|---|---|---|
| Bitcoin | Bitcoin | 10 | 0.000001 | 0.000008 | 0 |
| ACH | US Dollar | 6 | 0.01 | 0.02 | 0 |
| ACH | Euro | 2 | 0.08 | 0.08 | 0 |

**Findings:**
- 18 rows (9 pairs) are identical in every column, all tiny amounts and none labelled as laundering. They look like an artefact of the data generator, but the source has no transaction ID to prove it. → **Decision 009:** keep them, flag them with `is_exact_duplicate` and give every row a deterministic `transaction_id`.

## 04 – Payment formats and currencies

| Payment format | Transactions | Share | Laundering | Laundering share |
|---|---|---|---|---|
| Cheque | 1,864,331 | 36.71 % | 324 | 0.017 % |
| Credit Card | 1,323,324 | 26.06 % | 206 | 0.016 % |
| ACH | 600,797 | 11.83 % | 4,483 | 0.746 % |
| Cash | 490,891 | 9.67 % | 108 | 0.022 % |
| Reinvestment | 481,056 | 9.47 % | 0 | 0 % |
| Wire | 171,855 | 3.38 % | 0 | 0 % |
| Bitcoin | 146,091 | 2.88 % | 56 | 0.038 % |

Of the 15 payment currencies, US Dollar (37 %) and Euro (23 %) dominate. The laundering share is between 0.04 % and 0.12 % in every currency except Saudi Riyal, at 0.42 %.

**Findings:**
- ACH carries 87 % of all laundering (4,483 of 5,177) and has a laundering share seven times the base rate. In the simulation, laundering moves mainly as bank transfers.
- Reinvestment and Wire contain no laundering at all.
- These are strong signals, but the rules deliberately do not use payment format or currency: they describe how money moves between accounts, so a handler can explain an alert as a pattern rather than as "it was ACH". Using format or currency would be a natural next step for a scoring model.

## 05 – Counterparties per account

Self-transfers and exact duplicates excluded, as in the rules. Labels not used.

| Measure | Accounts | Median | p90 | p99 | p99.9 | Max |
|---|---|---|---|---|---|---|
| Receivers per sender (fan-out) | 305,756 | 1 | 4 | 11 | 17 | 14,230 |
| Senders per receiver (fan-in) | 284,394 | 2 | 4 | 10 | 48 | 545 |

**Findings:**
- A normal account deals with one to a few counterparties. Ten or more is rare: about the 99th percentile for both directions. → **Decision 012:** fan-out and fan-in thresholds of 10.
- Decision 012 gives the fan-in 99th percentile as 9. `approx_quantiles` here gives 10. The percentile is approximate and the threshold sits at the boundary either way, so it is unchanged.
- The fan-out maximum of 14,230 receivers belongs to accounts far beyond any customer, the same accounts that query 06 isolates as hubs.

## 06 – Transactions per account

| Accounts | Median | p99 | p99.9 | Max | Accounts with 1,000 or more | Smallest of those |
|---|---|---|---|---|---|---|
| 422,734 | 10 | 116 | 180 | 169,756 | 15 | 6,468 |

**Findings:**
- Activity is extremely skewed. The median account has 10 transactions and 99.9 % have at most 180, while 15 accounts have between 6,468 and 169,756. No account has between 1,000 and 6,467 transactions, so a limit of 1,000 falls in a wide gap and separates them cleanly. → **Decision 015:** hub accounts are evaluated and shown separately.

## 07 – Known laundering patterns

| Pattern | Attempts | Transactions | Min | Median | Max | Average duration (days) |
|---|---|---|---|---|---|---|
| CYCLE | 54 | 287 | 2 | 4 | 12 | 2.7 |
| GATHER-SCATTER | 51 | 716 | 2 | 14 | 28 | 5.4 |
| BIPARTITE | 49 | 263 | 1 | 4 | 15 | 0.9 |
| FAN-OUT | 48 | 342 | 1 | 7 | 16 | 2.6 |
| SCATTER-GATHER | 44 | 626 | 2 | 14 | 32 | 3.2 |
| STACK | 43 | 466 | 2 | 10 | 30 | 2.6 |
| RANDOM | 41 | 191 | 1 | 3 | 11 | 1.8 |
| FAN-IN | 40 | 318 | 1 | 8 | 16 | 2.9 |

**Findings:**
- The eight pattern types are fairly evenly spread. The rules target three of them (FAN-OUT, FAN-IN, CYCLE): 142 of 370 attempts (38 %). The other five are combinations or random flows that simple rules cannot describe, which is a stated limitation.
- Attempts are short: on average 1–5 days. Cycles average 2.7 days, so a 7-day window covers them (decision 014).
- Cycles have up to 12 transactions, while the cycle rule looks for 2–3 hops. That limits cycle recall (decisions 012 and 014).

## What the profiling decided

| Finding | Decision |
|---|---|
| Bank IDs written differently in the two files; account numbers not unique across banks | 010 |
| 18 identical rows and no transaction ID | 009 |
| Counterparties per account: 99th percentile about 10 | 012 |
| Cycles last a few days | 014 |
| 15 accounts with 6,468+ transactions, far above the rest | 015 |
| Laundering is 0.1 % of transactions | Precision and lift as the measures (012, 013) |
