"""Dagster definitions for the AML transaction monitoring pipeline.

The raw tables and every dbt model, seed and test in transform/ are Dagster
assets, so the whole chain from the source files to the marts is visible as
one graph in the Dagster UI.

Two jobs:
- daily_dbt_build runs `dbt build` (models and tests in dependency order).
  A daily schedule runs it; schedules start stopped.
- full_rebuild loads the raw tables from the files in data/raw and then runs
  `dbt build`. It is started by hand, for example to reset the BigQuery
  sandbox's 60-day table expiry.

Run locally from the repository root:

    uv run dagster dev -f orchestration/definitions.py

The process needs the same environment as a manual run: Google Application
Default Credentials, the DBT_PSEUDONYM_SALT variable (read from .env) and,
for full_rebuild, the source files in data/raw.
"""

from pathlib import Path

import dagster as dg
from dagster_dbt import (
    DbtCliResource,
    DbtProject,
    build_schedule_from_dbt_selection,
    dbt_assets,
)
from google.cloud import bigquery

from ingestion import load_raw

# transform/ holds both dbt_project.yml and profiles.yml.
DBT_PROJECT_DIR = Path(__file__).resolve().parent.parent / "transform"

dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR,
    profiles_dir=DBT_PROJECT_DIR,
)

# In `dagster dev`, compile manifest.json from the current dbt code so the
# asset graph always matches the models on disk.
dbt_project.prepare_if_dev()


# ===== RAW LAYER =====
# The asset keys match the dbt source aml_raw, so dbt's staging models depend
# on these assets and the graph runs from the source files to the marts.

RAW_GROUP = "raw"


def _bigquery_client() -> bigquery.Client:
    return bigquery.Client(project=load_raw.PROJECT_ID, location=load_raw.LOCATION)


def _raw_csv_asset(table_name: str) -> dg.AssetsDefinition:
    spec = load_raw.CSV_TABLES[table_name]

    @dg.asset(
        key=["aml_raw", table_name],
        group_name=RAW_GROUP,
        description=f"Raw {table_name} from data/raw/{spec['file']}, all columns STRING.",
        kinds={"bigquery"},
    )
    def _asset() -> dg.MaterializeResult:
        row_count = load_raw.load_csv_table(_bigquery_client(), table_name, spec)
        return dg.MaterializeResult(metadata={"row_count": row_count})

    return _asset


raw_transactions = _raw_csv_asset("transactions")
raw_accounts = _raw_csv_asset("accounts")


@dg.asset(
    key=["aml_raw", "patterns"],
    group_name=RAW_GROUP,
    description=f"Laundering patterns parsed from data/raw/{load_raw.PATTERNS_FILE}, one row per transaction.",
    kinds={"bigquery"},
)
def raw_patterns() -> dg.MaterializeResult:
    row_count = load_raw.load_patterns(_bigquery_client())
    return dg.MaterializeResult(metadata={"row_count": row_count})


RAW_ASSETS = [raw_transactions, raw_accounts, raw_patterns]


# ===== DBT =====


@dbt_assets(manifest=dbt_project.manifest_path)
def aml_dbt_assets(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    """Build all dbt models and run their tests in dependency order."""
    yield from dbt.cli(["build"], context=context).stream()


# ===== JOBS AND SCHEDULES =====

# Runs the full dbt build every morning. Schedules start stopped and are
# turned on in the UI, so nothing runs against BigQuery by accident.
daily_dbt_build = build_schedule_from_dbt_selection(
    [aml_dbt_assets],
    job_name="daily_dbt_build",
    cron_schedule="0 6 * * *",
    execution_timezone="Europe/Stockholm",
)

# Loads the raw tables, then builds everything that depends on them.
full_rebuild = dg.define_asset_job(
    name="full_rebuild",
    selection=dg.AssetSelection.groups(RAW_GROUP).downstream(),
    description="Load the raw tables from data/raw, then run dbt build. Started by hand.",
)

defs = dg.Definitions(
    assets=[*RAW_ASSETS, aml_dbt_assets],
    jobs=[full_rebuild],
    schedules=[daily_dbt_build],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
