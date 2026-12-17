"""Response models for the AML API.

Only pseudonymized or masked fields are exposed. The internal account key,
holder names and the laundering labels are never part of a response.
"""

from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["High", "Medium", "Low", "Hub"]
CombinationRiskLevel = Literal["High", "Medium", "Low"]


class Account(BaseModel):
    """One flagged account in the work list."""

    account_ref: str = Field(
        description="Pseudonymized account reference, ACC-xxxxxxxxxxxx."
    )
    holder_ref: str = Field(description="Pseudonymized account holder reference.")
    account_id_masked: str = Field(
        description="Account number with all but the last 4 digits masked."
    )
    entity_type: str | None = Field(
        description="Type of holder, for example Individual or Corporation."
    )
    bank_name: str | None
    risk_level: RiskLevel
    priority_rank: int = Field(
        description="Position in the work list. 1 is reviewed first."
    )
    expected_hit_rate: float | None = Field(
        description="Measured share of laundering accounts for the account's rule combination. "
        "Empty for hub accounts."
    )
    rule_combination: str = Field(
        description="The rules that flagged the account, for example FAN-OUT+FAN-IN."
    )
    is_fan_out: bool
    is_fan_in: bool
    is_cycle: bool
    fan_out_receivers: int | None
    fan_in_senders: int | None
    shortest_cycle_length: int | None
    transaction_count: int
    is_hub: bool


class AccountPage(BaseModel):
    """A page of the work list, in priority order."""

    total: int = Field(description="Number of accounts that match the filters.")
    limit: int
    offset: int
    items: list[Account]


class RuleCombination(BaseModel):
    """How often a combination of rules is right, measured on the labelled data."""

    rule_combination: str
    rule_count: int
    flagged_accounts: int
    precision: float = Field(
        description="Share of flagged accounts that are laundering accounts."
    )
    lift: float = Field(
        description="Precision divided by the base rate of laundering accounts."
    )
    risk_level: CombinationRiskLevel


class Health(BaseModel):
    status: Literal["ok"]
    