"""Tests for the AML API with an in-memory repository instead of BigQuery."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.main import app, get_repository

ACCOUNTS = [
    {
        "account_ref": f"ACC-00000000000{i}",
        "holder_ref": f"HOLDER-00000000000{i}",
        "account_id_masked": "****1234",
        "entity_type": "Individual" if i % 2 else "Corporation",
        "bank_name": "First Bank",
        "risk_level": "High" if i < 3 else "Medium",
        "priority_rank": i,
        "expected_hit_rate": 0.8 if i < 3 else 0.1,
        "rule_combination": "FAN-OUT+FAN-IN",
        "is_fan_out": True,
        "is_fan_in": True,
        "is_cycle": False,
        "fan_out_receivers": 12,
        "fan_in_senders": 11,
        "shortest_cycle_length": None,
        "transaction_count": 40,
        "is_hub": False,
    }
    for i in range(1, 6)
]

COMBINATIONS = [
    {
        "rule_combination": "FAN-OUT+FAN-IN",
        "rule_count": 2,
        "flagged_accounts": 20,
        "precision": 0.8,
        "lift": 66.0,
        "risk_level": "High",
    }
]


class FakeRepository:
    """Filters the accounts above the same way the BigQuery queries do."""

    def _matching(
        self, risk_level: str | None, entity_type: str | None
    ) -> list[dict[str, Any]]:
        return [
            a
            for a in ACCOUNTS
            if (risk_level is None or a["risk_level"] == risk_level)
            and (entity_type is None or a["entity_type"] == entity_type)
        ]

    def count_accounts(self, risk_level, entity_type):
        return len(self._matching(risk_level, entity_type))

    def list_accounts(self, risk_level, entity_type, limit, offset):
        return self._matching(risk_level, entity_type)[offset : offset + limit]

    def get_account(self, account_ref):
        return next((a for a in ACCOUNTS if a["account_ref"] == account_ref), None)

    def list_rule_combinations(self):
        return COMBINATIONS


@pytest.fixture
def client():
    app.dependency_overrides[get_repository] = FakeRepository
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_does_not_need_bigquery(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_accounts_come_in_priority_order_with_a_total(client):
    body = client.get("/v1/accounts").json()
    assert body["total"] == 5
    assert [a["priority_rank"] for a in body["items"]] == [1, 2, 3, 4, 5]


def test_accounts_can_be_filtered_and_paged(client):
    body = client.get(
        "/v1/accounts", params={"risk_level": "High", "limit": 1, "offset": 1}
    ).json()
    assert body["total"] == 2
    assert [a["priority_rank"] for a in body["items"]] == [2]


@pytest.mark.parametrize(
    "params",
    [{"risk_level": "Critical"}, {"limit": 0}, {"limit": 501}, {"offset": -1}],
)
def test_invalid_query_parameters_are_rejected(client, params):
    assert client.get("/v1/accounts", params=params).status_code == 422


def test_one_account_by_reference(client):
    response = client.get("/v1/accounts/ACC-000000000003")
    assert response.status_code == 200
    assert response.json()["priority_rank"] == 3


def test_unknown_reference_gives_404(client):
    assert client.get("/v1/accounts/ACC-FFFFFFFFFFFF").status_code == 404


def test_malformed_reference_is_rejected_before_any_query(client):
    assert client.get("/v1/accounts/1234567890").status_code == 422


def test_responses_never_contain_the_internal_account_key(client):
    body = (
        client.get("/v1/accounts").text
        + client.get("/v1/accounts/ACC-000000000001").text
    )
    assert "account_key" not in body


def test_rule_combinations(client):
    body = client.get("/v1/rule-combinations").json()
    assert body[0]["rule_combination"] == "FAN-OUT+FAN-IN"
    assert body[0]["precision"] == 0.8
    