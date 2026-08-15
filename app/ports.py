from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.models import (
    Account,
    FinancialTransaction,
    ProviderAccountInput,
    ProviderSnapshot,
    ProviderTransactionInput,
)


class BankingProviderAdapter(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_accounts(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def get_transactions(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    def snapshot(self) -> ProviderSnapshot:
        accounts = [
            Account(
                account_id=validated.id,
                owner=validated.owner,
                type=validated.type,
                currency=validated.currency,
                available_balance=validated.available_balance,
                provider=self.provider_name,
            )
            for validated in [ProviderAccountInput.model_validate(item) for item in self.get_accounts()]
        ]
        transactions = [
            FinancialTransaction(
                transaction_id=validated.id,
                account_id=validated.account_id,
                amount=validated.amount,
                currency=validated.currency,
                occurred_at=self._parse_datetime(validated.date),
                counterparty=validated.counterparty,
                description=validated.description,
                provider=self.provider_name,
            )
            for validated in [ProviderTransactionInput.model_validate(item) for item in self.get_transactions()]
        ]
        return ProviderSnapshot(accounts=accounts, transactions=transactions)

    @staticmethod
    def _parse_datetime(raw_value: str | None) -> datetime:
        if not raw_value:
            raise ValueError("transaction date is required")
        return datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
