"""AML transaction monitoring API (decision 021).

A small read-only REST API over the pseudonymized marts, for systems that
consume the work list, such as a case management tool. It runs behind the
Kong gateway, which handles the API key and rate limiting, and it is not
reachable from outside the Docker network.

Run with the gateway (from the repository root):

    docker compose up --build

Run on its own for development:

    uv run uvicorn api.main:app --reload --port 8080
"""

import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query
from google.cloud import bigquery

from api.models import Account, AccountPage, Health, RiskLevel, RuleCombination
from api.repository import AccountRepository, BigQueryRepository

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "aml-monitoring-christocar")
LOCATION = "EU"

app = FastAPI(
    title="AML transaction monitoring API",
    version="1.0.0",
    description=(
        "Read-only access to the prioritized work list of flagged accounts and to "
        "how often each rule combination is right. All account holders are "
        "pseudonymized and all account numbers masked."
    ),
)


@lru_cache
def get_repository() -> AccountRepository:
    """One BigQuery client per process, authenticated with ADC."""
    client = bigquery.Client(project=PROJECT_ID, location=LOCATION)
    return BigQueryRepository(client, PROJECT_ID)


Repository = Annotated[AccountRepository, Depends(get_repository)]


@app.get("/health", response_model=Health, tags=["operations"])
def health() -> Health:
    """Liveness check for Docker. Does not call BigQuery."""
    return Health(status="ok")


@app.get("/v1/accounts", response_model=AccountPage, tags=["accounts"])
def list_accounts(
    repository: Repository,
    risk_level: RiskLevel | None = None,
    entity_type: Annotated[str | None, Query(max_length=50)] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AccountPage:
    """The work list of flagged accounts, highest priority first."""
    total = repository.count_accounts(risk_level, entity_type)
    rows = repository.list_accounts(risk_level, entity_type, limit, offset)
    return AccountPage(
        total=total,
        limit=limit,
        offset=offset,
        items=[Account(**row) for row in rows],
    )


@app.get("/v1/accounts/{account_ref}", response_model=Account, tags=["accounts"])
def get_account(
    repository: Repository,
    account_ref: Annotated[str, Path(pattern=r"^ACC-[0-9A-F]{12}$")],
) -> Account:
    """One flagged account by its pseudonymized reference."""
    row = repository.get_account(account_ref)
    if row is None:
        raise HTTPException(
            status_code=404, detail="No flagged account with that reference."
        )
    return Account(**row)


@app.get(
    "/v1/rule-combinations", response_model=list[RuleCombination], tags=["evaluation"]
)
def list_rule_combinations(repository: Repository) -> list[RuleCombination]:
    """Measured hit rate per rule combination, best first."""
    return [RuleCombination(**row) for row in repository.list_rule_combinations()]
    