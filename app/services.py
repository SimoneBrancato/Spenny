from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models import Account, FinancialTransaction, ReconciliationResult
from app.ports import BankingProviderAdapter


class FinanceAggregationService:
    def __init__(self, providers: list[BankingProviderAdapter]):
        self.providers = providers

    def sync_all(self) -> dict[str, Any]:
        all_accounts: list[Account] = []
        all_transactions: list[FinancialTransaction] = []

        for provider in self.providers:
            snapshot = provider.snapshot()
            all_accounts.extend(snapshot.accounts)
            all_transactions.extend(snapshot.transactions)

        reconciliation = self._reconcile(all_transactions)
        return {
            "accounts": all_accounts,
            "transactions": all_transactions,
            "reconciliation": {
                "duplicate_count": reconciliation.duplicate_count,
                "matched_transfer_count": reconciliation.matched_transfer_count,
                "anomalies": reconciliation.anomalies,
            },
            "snapshot_time": datetime.utcnow(),
        }

    def _reconcile(self, transactions: list[FinancialTransaction]) -> ReconciliationResult:
        seen: set[tuple[str, float, str, str, str]] = set()
        unique_transactions: list[FinancialTransaction] = []
        duplicate_count = 0

        for transaction in transactions:
            timestamp = transaction.occurred_at.isoformat() if transaction.occurred_at else ""
            key = (
                transaction.account_id,
                transaction.amount,
                timestamp,
                transaction.counterparty,
                transaction.description,
            )
            if key in seen:
                duplicate_count += 1
                continue
            seen.add(key)
            unique_transactions.append(transaction)

        matched_transfer_count = 0
        anomalies: list[dict[str, Any]] = []
        matched_ids: set[str] = set()

        for transaction in unique_transactions:
            if transaction.transaction_id in matched_ids:
                continue
            counterpart = self._find_transfer_counterpart(transaction, unique_transactions)
            if counterpart is not None and counterpart.transaction_id not in matched_ids:
                matched_ids.add(transaction.transaction_id)
                matched_ids.add(counterpart.transaction_id)
                matched_transfer_count += 1
                if transaction.amount + counterpart.amount != 0:
                    anomalies.append(
                        {
                            "transaction_id": transaction.transaction_id,
                            "counterpart_id": counterpart.transaction_id,
                            "issue": "amount mismatch",
                        }
                    )

        return ReconciliationResult(
            duplicate_count=duplicate_count,
            matched_transfer_count=matched_transfer_count,
            anomalies=anomalies,
        )

    @staticmethod
    def _find_transfer_counterpart(
        transaction: FinancialTransaction,
        transactions: list[FinancialTransaction],
    ) -> FinancialTransaction | None:
        for candidate in transactions:
            if candidate.transaction_id == transaction.transaction_id:
                continue
            if (
                candidate.amount == -transaction.amount
                and candidate.counterparty == transaction.counterparty
                and candidate.occurred_at == transaction.occurred_at
            ):
                return candidate
        return None
