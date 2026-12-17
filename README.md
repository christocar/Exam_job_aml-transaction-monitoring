# AML transaction monitoring

An end-to-end data platform that detects suspicious money-laundering patterns in bank transactions and gives investigators a prioritized work list they can act on.

Built on GCP (BigQuery) with dbt, Dagster, Terraform, GitHub Actions, Streamlit, FastAPI and Kong. Degree project, Data Engineering DE25, STI. Christoffer Carlsson.

## The problem

Banks must monitor transactions for money laundering, but rule-based monitoring produces far more alerts than investigators can review, and a bare risk score does not say why an account was flagged. This platform:

- detects three named laundering patterns (fan-out, fan-in and cycles) with explainable rules,
- measures how often each combination of rules is right, and turns that into risk levels and a work list order,
- shows the result in a dashboard for investigators without a technical background, and through an API for other systems,
- treats the synthetic data as real bank data: pseudonymized references, masked account numbers, no labels in the user-facing layer.

## Architecture

```mermaid
flowchart LR
    files["IBM AML HI-Small<br/>source files"] -->|load jobs| raw[("aml_raw<br/>STRING copy")]
    raw --> staging[("aml_staging<br/>typed views")]
    staging --> warehouse[("aml_warehouse<br/>star schema")]
    warehouse --> marts[("aml_marts<br/>rules, evaluation,<br/>risk view")]
    marts --> dashboard["Streamlit<br/>dashboard"]
    marts --> api["FastAPI"] --> kong["Kong gateway"] --> consumer["Other systems"]

    dagster["Dagster"] -.->|orchestrates| raw
    dagster -.-> marts
    gha["GitHub Actions"] -.->|dbt build on main| marts
    tf["Terraform"] -.->|datasets, identity| raw
```

| Layer | Tool | What it does |
|---|---|---|
| Ingestion | BigQuery load jobs (`ingestion/`) | Loads the source files as an exact STRING copy with row count checks |
| Transformation | dbt Core 1.12 (`transform/`) | Staging, star schema and marts, 23 models and 199 data tests |
| Orchestration | Dagster (`orchestration/`) | One asset graph from source files to marts; daily schedule and a full rebuild job |
| Infrastructure | Terraform (`infra/terraform/`) | BigQuery datasets, service account, keyless login for GitHub Actions |
| CI/CD | GitHub Actions (`.github/workflows/`) | Checks every pull request; builds dbt in BigQuery on merge to `main` |
| Presentation | Streamlit (`dashboard/`) | Work list, account review and rule quality, in Swedish and English |
| Integration | FastAPI + Kong (`api/`, `gateway/`) | Read-only API behind a gateway with API key, rate limiting and request IDs |

More detail in [docs/architecture.md](docs/architecture.md).

## Data

[IBM Transactions for Anti Money Laundering](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml), the HI-Small variant: 5,078,345 synthetic transactions between 518,581 accounts over 18 days, of which 0.10 % are labelled as laundering. A patterns file lists 370 known laundering attempts of eight types.

How the data was explored, and what that decided, is in [docs/data_profiling.md](docs/data_profiling.md).

## Results

Each flagged account gets the risk level of its rule combination, measured on the labelled data. The base rate of laundering accounts is 1.2 %.

| Rule combination | Accounts | Laundering accounts | Hit rate | Risk level |
|---|---:|---:|---:|---|
| Fan-out + fan-in | 20 | 16 | 80.0 % | High |
| Fan-out + cycle | 10 | 7 | 70.0 % | High |
| Fan-in | 1,927 | 188 | 9.8 % | Medium |
| Cycle | 5,278 | 508 | 9.6 % | Medium |
| Fan-in + cycle | 951 | 81 | 8.5 % | Medium |
| Fan-out | 5,211 | 130 | 2.5 % | Low |

15 hub accounts (6,468 to 169,756 transactions each) are shown separately, since their hit rate would only reflect their size. The figures are in-sample: the rules were evaluated on the same data they were designed on.

## Getting started

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python and all packages)
- [gcloud CLI](https://cloud.google.com/sdk/docs/install), logged in with `gcloud auth application-default login`
- Terraform 1.9 or later, **64-bit** (see [docs/infrastructure.md](docs/infrastructure.md))
- Docker, for the API and gateway
- The three HI-Small files from Kaggle in `data/raw/`: `HI-Small_Trans.csv`, `HI-Small_accounts.csv`, `HI-Small_Patterns.txt`

### Setup

```bash
uv sync
cp .env.example .env    # fill in the values; .env is never committed
```

`.env` holds the pseudonymization salt, the gateway's API key and the path to your gcloud login. Each value is explained in `.env.example`.

### Infrastructure

```bash
cp infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
cd infra/terraform
terraform init
terraform plan -out=tfplan    # the last line must say "0 to destroy"
terraform apply tfplan
```

### Build the data

With Dagster (recommended):

```bash
uv run dagster dev -f orchestration/definitions.py
```

Open http://127.0.0.1:3000, go to **Jobs → full_rebuild** and click **Materialize all**. It loads the raw tables and runs `dbt build`, about 4 minutes.

Or by hand:

```bash
uv run python ingestion/load_raw.py
cd transform
uv run dbt build
```

### Dashboard

```bash
uv run streamlit run dashboard/app.py
```

### API and gateway

```bash
docker compose up --build -d
KEY=$(grep '^KONG_API_KEY=' .env | cut -d= -f2-)
curl -H "apikey: $KEY" "http://127.0.0.1:8000/v1/accounts?risk_level=High&limit=5"
docker compose down
```

Endpoints: `/v1/accounts`, `/v1/accounts/{account_ref}` and `/v1/rule-combinations`. Requests without a valid key get 401.

### Tests

```bash
uv run pytest          # 45 unit tests for the dashboard helpers and the API
uv run ruff check .
cd transform && uv run dbt test    # 199 data tests in BigQuery
```

## CI/CD

| When | What runs |
|---|---|
| Every pull request | ruff, pytest, `dbt parse`, Dagster validation, Terraform `fmt` and `validate`, compose and Kong config checks, API image build and health check |
| Merge to `main` that touches dbt | `dbt build` in BigQuery, logged in through Workload Identity Federation without any key file. Off until `DBT_BUILD_ENABLED` is `true` |

## Security and privacy

- Account holders get salted SHA-256 references; account numbers are masked. The salt lives only in `.env` and a GitHub secret, and dbt stops if it is missing (decision 016).
- The laundering labels are used only to evaluate the rules, never as rule input and never in the dashboard or API.
- GitHub Actions has no stored GCP key. Only this repository's `main` branch can act as the `dbt-ci` service account, which can read the raw data and write the dbt datasets, nothing else.
- Terraform cannot delete the datasets (`prevent_destroy`).
- The API is reachable only through Kong, which requires a key and limits the request rate.

## Limitations

- **BigQuery sandbox:** no billing account, so no Cloud Run or Cloud Storage. The API, gateway and Dagster run locally, Terraform state is local, and tables expire 60 days after they are built (a `full_rebuild` resets that).
- **In-sample evaluation:** hit rates are measured on the data the rules were tuned on.
- **Three of eight patterns:** the rules target fan-out, fan-in and cycles (142 of 370 known attempts). Cycles are searched with 2–3 hops, while the data has cycles of up to 12 transactions.
- **Batch, not real time:** the data is a static file. The daily schedule shows how a live flow would run.

## Documentation

| Document | Content |
|---|---|
| [docs/decisions.md](docs/decisions.md) | 21 architecture decisions with context and consequences |
| [docs/data_profiling.md](docs/data_profiling.md) | Exploration of the source data and what it decided |
| [docs/architecture.md](docs/architecture.md) | Layers, models and data flow |
| [docs/infrastructure.md](docs/infrastructure.md) | Terraform setup, routine and troubleshooting |
| [docs/star_schema.dbml](docs/star_schema.dbml) | The warehouse star schema |

## Repository structure

```
.github/workflows/   CI (pull requests) and CD (dbt build on main)
api/                 FastAPI app and its Docker image
dashboard/           Streamlit dashboard
data/raw/            Source files (gitignored)
docs/                Decisions, profiling, architecture, infrastructure
gateway/             Kong declarative configuration
infra/terraform/     GCP infrastructure
ingestion/           Raw load into BigQuery
orchestration/       Dagster definitions
tests/               pytest unit tests
transform/           dbt project: models, tests and analyses
docker-compose.yml   API behind Kong, locally
```

## AI assistance

Parts of the code and documentation were written with help from Claude (Anthropic). How AI was used is declared in the degree project report.