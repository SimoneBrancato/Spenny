from __future__ import annotations

import json
import urllib.request
from typing import Any, Protocol

from app.ports import BankingProviderAdapter


class HttpResponse(Protocol):
    def raise_for_status(self) -> None: ...
    def json(self) -> dict[str, Any]: ...


class SupportsHttpGet(Protocol):
    def get(self, url: str, headers: dict[str, str] | None = None, timeout: float | None = None) -> HttpResponse: ...


class UrllibHttpClient:
    def get(self, url: str, headers: dict[str, str] | None = None, timeout: float | None = None) -> HttpResponse:
        request = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(request, timeout=timeout or 10) as response:
            payload = response.read().decode("utf-8")
            return _JsonResponse(json.loads(payload))


class _JsonResponse:
    def __init__(self, payload: dict[str, Any]):
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return self._payload


class FinecoProviderAdapter(BankingProviderAdapter):
    provider_name = "fineco"

    def __init__(self, accounts: list[dict[str, Any]] | None = None, transactions: list[dict[str, Any]] | None = None):
        self._accounts = accounts or []
        self._transactions = transactions or []

    def get_accounts(self) -> list[dict[str, Any]]:
        return self._accounts

    def get_transactions(self) -> list[dict[str, Any]]:
        return self._transactions


class PostepayProviderAdapter(BankingProviderAdapter):
    provider_name = "postepay"

    def __init__(self, accounts: list[dict[str, Any]] | None = None, transactions: list[dict[str, Any]] | None = None):
        self._accounts = accounts or []
        self._transactions = transactions or []

    def get_accounts(self) -> list[dict[str, Any]]:
        return self._accounts

    def get_transactions(self) -> list[dict[str, Any]]:
        return self._transactions


class EnableBankingProviderAdapter(BankingProviderAdapter):
    provider_name = "enable_banking"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.enablebanking.com",
        http_client: SupportsHttpGet | None = None,
        accounts: list[dict[str, Any]] | None = None,
        transactions: list[dict[str, Any]] | None = None,
    ):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._http_client = http_client or UrllibHttpClient()
        self._accounts = accounts or []
        self._transactions = transactions or []

    def get_accounts(self) -> list[dict[str, Any]]:
        if self._accounts:
            return self._accounts
        payload = self._request("/accounts")
        raw_accounts = payload.get("accounts", [])
        self._accounts = [
            {
                "id": account.get("id"),
                "owner": account.get("owner", "Unknown"),
                "type": account.get("type", "unknown"),
                "currency": account.get("currency", "EUR"),
                "available_balance": account.get("available_balance", 0.0),
            }
            for account in raw_accounts
        ]
        return self._accounts

    def get_transactions(self) -> list[dict[str, Any]]:
        if self._transactions:
            return self._transactions
        payload = self._request("/transactions")
        raw_transactions = payload.get("transactions", [])
        self._transactions = [
            {
                "id": transaction.get("id"),
                "account_id": transaction.get("account_id"),
                "amount": transaction.get("amount"),
                "currency": transaction.get("currency", "EUR"),
                "date": transaction.get("date"),
                "counterparty": transaction.get("counterparty", "Unknown"),
                "description": transaction.get("description", ""),
            }
            for transaction in raw_transactions
        ]
        return self._transactions

    def _request(self, endpoint: str) -> dict[str, Any]:
        if self._http_client is None:
            raise RuntimeError("Enable Banking HTTP client is not configured")

        url = f"{self._base_url}{endpoint}"
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        response = self._http_client.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
