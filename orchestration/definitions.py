"""Dagster definitions for the AML transaction monitoring pipeline.

Every dbt model, seed and test in transform/ becomes a Dagster asset, so the
whole chain from staging to marts is visible as one graph in the Dagster UI.
A daily schedule runs `dbt build`, which builds the models and runs the tests
in dependency order.

Run locally from the repository root:

    uv run dagster dev -f orchestration/definitions.py

The process needs the same environment as a manual dbt run: Google
Application Default Credentials and the DBT_PSEUDONYM_SALT variable.
"""

from pathlib import Path

import dagster as dg
from dagster_dbt import (
    DbtCliResource,
    DbtProject,
    build_schedule_from_dbt_selection,
    dbt_assets,
)

# transform/ holds both dbt_project.yml and profiles.yml.
DBT_PROJECT_DIR = Path(__file__).resolve().parent.parent / "transform"

dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR,
    profiles_dir=DBT_PROJECT_DIR,
)

# In `dagster dev`, compile manifest.json from the current dbt code so the
# asset graph always matches the models on disk.
dbt_project.prepare_if_dev()


@dbt_assets(manifest=dbt_project.manifest_path)
def aml_dbt_assets(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    """Build all dbt models and run their tests in dependency order."""
    yield from dbt.cli(["build"], context=context).stream()


# Runs the full dbt build every morning. Schedules start stopped and are
# turned on in the UI, so nothing runs against BigQuery by accident.
daily_dbt_build = build_schedule_from_dbt_selection(
    [aml_dbt_assets],
    job_name="daily_dbt_build",
    cron_schedule="0 6 * * *",
    execution_timezone="Europe/Stockholm",
)

defs = dg.Definitions(
    assets=[aml_dbt_assets],
    schedules=[daily_dbt_build],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
