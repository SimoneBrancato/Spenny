from datetime import datetime
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.adapters import (
    EnableBankingProviderAdapter,
    FinecoProviderAdapter,
    PostepayProviderAdapter,
)
from app.models import ProviderAccountInput, ProviderTransactionInput
from app.services import FinanceAggregationService


def test_provider_adapters_normalize_transactions_to_common_model() -> None:
    fineco = FinecoProviderAdapter(
        accounts=[
            {
                "id": "fineco-1",
                "owner": "Alice",
                "type": "checking",
                "currency": "EUR",
                "available_balance": 2500.0,
            }
        ],
        transactions=[
            {
                "id": "txn-1",
                "account_id": "fineco-1",
                "amount": -42.5,
                "currency": "EUR",
                "date": "2026-08-01T09:00:00Z",
                "counterparty": "Supermarket",
                "description": "Groceries",
            }
        ],
    )
    postepay = PostepayProviderAdapter(
        accounts=[
            {
                "id": "postepay-1",
                "owner": "Alice",
                "type": "wallet",
                "currency": "EUR",
                "available_balance": 300.0,
            }
        ],
        transactions=[
            {
                "id": "txn-2",
                "account_id": "postepay-1",
                "amount": 150.0,
                "currency": "EUR",
                "date": "2026-08-02T11:30:00Z",
                "counterparty": "Salary",
                "description": "Income",
            }
        ],
    )
    enable = EnableBankingProviderAdapter(
        accounts=[{"id": "eb-1", "owner": "Alice", "type": "savings", "currency": "EUR", "available_balance": 10000.0}],
        transactions=[
            {
                "id": "txn-3",
                "account_id": "eb-1",
                "amount": -18.0,
                "currency": "EUR",
                "date": "2026-08-03T08:00:00Z",
                "counterparty": "Coffee Shop",
                "description": "Coffee",
            }
        ],
    )

    service = FinanceAggregationService([fineco, postepay, enable])
    summary = service.sync_all()

    assert len(summary["accounts"]) == 3
    assert len(summary["transactions"]) == 3
    assert summary["transactions"][0].amount == -42.5
    assert summary["transactions"][0].provider == "fineco"
    assert all(txn.occurred_at for txn in summary["transactions"])


def test_reconciliation_catches_duplicates_and_transfers() -> None:
    fineco = FinecoProviderAdapter(
        accounts=[
            {
                "id": "fineco-1",
                "owner": "Alice",
                "type": "checking",
                "currency": "EUR",
                "available_balance": 700.0,
            }
        ],
        transactions=[
            {
                "id": "txn-100",
                "account_id": "fineco-1",
                "amount": -50.0,
                "currency": "EUR",
                "date": "2026-08-05T12:00:00Z",
                "counterparty": "Transfer",
                "description": "Transfer to savings",
            },
            {
                "id": "txn-101",
                "account_id": "fineco-1",
                "amount": -50.0,
                "currency": "EUR",
                "date": "2026-08-05T12:00:00Z",
                "counterparty": "Transfer",
                "description": "Transfer to savings",
            },
        ],
    )
    savings = EnableBankingProviderAdapter(
        accounts=[
            {
                "id": "eb-1",
                "owner": "Alice",
                "type": "savings",
                "currency": "EUR",
                "available_balance": 500.0,
            }
        ],
        transactions=[
            {
                "id": "txn-200",
                "account_id": "eb-1",
                "amount": 50.0,
                "currency": "EUR",
                "date": "2026-08-05T12:00:00Z",
                "counterparty": "Transfer",
                "description": "Transfer from checking",
            }
        ],
    )

    service = FinanceAggregationService([fineco, savings])
    result = service.sync_all()

    assert result["reconciliation"]["duplicate_count"] == 1
    assert result["reconciliation"]["matched_transfer_count"] == 1
    assert result["reconciliation"]["anomalies"] == []


def test_backend_keeps_persistence_and_output_outside_domain_logic() -> None:
    fineco = FinecoProviderAdapter(
        accounts=[
            {
                "id": "fineco-1",
                "owner": "Alice",
                "type": "checking",
                "currency": "EUR",
                "available_balance": 120.0,
            }
        ],
        transactions=[
            {
                "id": "txn-a",
                "account_id": "fineco-1",
                "amount": -15.0,
                "currency": "EUR",
                "date": "2026-08-08T09:00:00Z",
                "counterparty": "Groceries",
                "description": "Groceries",
            }
        ],
    )

    service = FinanceAggregationService([fineco])
    summary = service.sync_all()

    assert summary["accounts"][0].account_id == "fineco-1"
    assert summary["transactions"][0].counterparty == "Groceries"
    assert isinstance(summary["snapshot_time"], datetime)


def test_provider_payloads_are_validated_by_pydantic() -> None:
    with pytest.raises(ValidationError):
        ProviderAccountInput.model_validate(
            {
                "id": "fineco-1",
                "owner": "Alice",
                "type": "checking",
                "currency": "EUR",
                "available_balance": "not-a-number",
            }
        )

    with pytest.raises(ValidationError):
        ProviderTransactionInput.model_validate(
            {
                "id": "txn-1",
                "account_id": "fineco-1",
                "amount": "invalid",
                "currency": "EUR",
                "date": "2026-08-01T09:00:00Z",
                "counterparty": "Coffee",
                "description": "Coffee",
            }
        )


def test_enable_banking_adapter_fetches_real_payloads_via_http_client() -> None:
    class DummyResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return self._payload

    def fake_get(
        url: str,
        headers: dict[str, str] | None = None,
        timeout: float | None = None,
    ) -> DummyResponse:
        if url.endswith("/accounts"):
            return DummyResponse(
                {
                    "accounts": [
                        {
                            "id": "enable-acc-1",
                            "owner": "Alice",
                            "type": "checking",
                            "currency": "EUR",
                            "available_balance": 745.5,
                        }
                    ]
                }
            )
        if url.endswith("/transactions"):
            return DummyResponse(
                {
                    "transactions": [
                        {
                            "id": "enable-txn-1",
                            "account_id": "enable-acc-1",
                            "amount": -12.99,
                            "currency": "EUR",
                            "date": "2026-08-09T10:00:00Z",
                            "counterparty": "Gym",
                            "description": "Membership",
                        }
                    ]
                }
            )
        raise AssertionError(f"unexpected url: {url}")

    http_client = MagicMock()
    http_client.get.side_effect = fake_get

    adapter = EnableBankingProviderAdapter(
        api_key="demo-key",
        base_url="https://api.example.com",
        http_client=http_client,
    )

    snapshot = adapter.snapshot()

    assert snapshot.accounts[0].account_id == "enable-acc-1"
    assert snapshot.accounts[0].provider == "enable_banking"
    assert snapshot.transactions[0].amount == -12.99
    assert snapshot.transactions[0].counterparty == "Gym"
