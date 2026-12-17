"""BigQuery access for the AML API.

All queries are parameterized and read only from the marts layer. The
repository is an interface, so the endpoints can be tested without
BigQuery.
"""

from typing import Any, Protocol

from google.cloud import bigquery

# Everything in mart_account_risk except account_key, the internal key that
# contains the real bank and account number.
ACCOUNT_COLUMNS = """
    account_ref,
    holder_ref,
    account_id_masked,
    entity_type,
    bank_name,
    risk_level,
    priority_rank,
    expected_hit_rate,
    rule_combination,
    is_fan_out,
    is_fan_in,
    is_cycle,
    fan_out_receivers,
    fan_in_senders,
    shortest_cycle_length,
    transaction_count,
    is_hub
"""

ACCOUNT_FILTERS = """
    (@risk_level is null or risk_level = @risk_level)
    and (@entity_type is null or entity_type = @entity_type)
"""


class AccountRepository(Protocol):
    def count_accounts(
        self, risk_level: str | None, entity_type: str | None
    ) -> int: ...

    def list_accounts(
        self, risk_level: str | None, entity_type: str | None, limit: int, offset: int
    ) -> list[dict[str, Any]]: ...

    def get_account(self, account_ref: str) -> dict[str, Any] | None: ...

    def list_rule_combinations(self) -> list[dict[str, Any]]: ...


class BigQueryRepository:
    """Reads the marts in BigQuery with the given client."""

    def __init__(self, client: bigquery.Client, project_id: str) -> None:
        self._client = client
        self._marts = f"{project_id}.aml_marts"

    def _rows(
        self, sql: str, params: list[bigquery.ScalarQueryParameter]
    ) -> list[dict[str, Any]]:
        job_config = bigquery.QueryJobConfig(query_parameters=params)
        return [
            dict(row) for row in self._client.query(sql, job_config=job_config).result()
        ]

    @staticmethod
    def _filter_params(risk_level: str | None, entity_type: str | None) -> list:
        return [
            bigquery.ScalarQueryParameter("risk_level", "STRING", risk_level),
            bigquery.ScalarQueryParameter("entity_type", "STRING", entity_type),
        ]

    def count_accounts(self, risk_level: str | None, entity_type: str | None) -> int:
        sql = f"""
            select count(*) as total
            from `{self._marts}.mart_account_risk`
            where {ACCOUNT_FILTERS}
        """
        return self._rows(sql, self._filter_params(risk_level, entity_type))[0]["total"]

    def list_accounts(
        self, risk_level: str | None, entity_type: str | None, limit: int, offset: int
    ) -> list[dict[str, Any]]:
        sql = f"""
            select {ACCOUNT_COLUMNS}
            from `{self._marts}.mart_account_risk`
            where {ACCOUNT_FILTERS}
            order by priority_rank
            limit @limit offset @offset
        """
        params = self._filter_params(risk_level, entity_type) + [
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
            bigquery.ScalarQueryParameter("offset", "INT64", offset),
        ]
        return self._rows(sql, params)

    def get_account(self, account_ref: str) -> dict[str, Any] | None:
        sql = f"""
            select {ACCOUNT_COLUMNS}
            from `{self._marts}.mart_account_risk`
            where account_ref = @account_ref
        """
        rows = self._rows(
            sql, [bigquery.ScalarQueryParameter("account_ref", "STRING", account_ref)]
        )
        return rows[0] if rows else None

    def list_rule_combinations(self) -> list[dict[str, Any]]:
        sql = f"""
            select rule_combination, rule_count, flagged_accounts, precision, lift, risk_level
            from `{self._marts}.rule_combination_evaluation`
            order by precision desc
        """
        return self._rows(sql, [])
        