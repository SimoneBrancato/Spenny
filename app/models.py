from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProviderAccountInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., min_length=1)
    owner: str = Field(..., min_length=1)
    type: str = Field(..., min_length=1)
    currency: str = Field(..., min_length=3, max_length=3)
    available_balance: float

    @field_validator("available_balance")
    @classmethod
    def validate_balance(cls, value: float) -> float:
        if value < 0:
            raise ValueError("available_balance cannot be negative")
        return value


class ProviderTransactionInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., min_length=1)
    account_id: str = Field(..., min_length=1)
    amount: float
    currency: str = Field(..., min_length=3, max_length=3)
    date: str
    counterparty: str = Field(default="Unknown")
    description: str = Field(default="")

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        if value == 0:
            raise ValueError("amount cannot be zero")
        return value

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return value


@dataclass(frozen=True)
class Account:
    account_id: str
    owner: str
    type: str
    currency: str
    available_balance: float
    provider: str


@dataclass(frozen=True)
class FinancialTransaction:
    transaction_id: str
    account_id: str
    amount: float
    currency: str
    occurred_at: datetime
    counterparty: str
    description: str
    provider: str


@dataclass
class ReconciliationResult:
    duplicate_count: int = 0
    matched_transfer_count: int = 0
    anomalies: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ProviderSnapshot:
    accounts: list[Account]
    transactions: list[FinancialTransaction]
