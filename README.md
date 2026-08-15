# Spenny

Spenny is a personal finance backend designed to aggregate data from multiple financial providers, normalize it into a common model, and keep the core domain independent from storage, export, and delivery mechanisms.

The project is intentionally technology-agnostic: the finance domain does not assume the data will be persisted in a database, written to a file, sent by email, or exported to a spreadsheet. Instead, it is structured around clear ports, adapters, and domain services so the implementation remains maintainable and extensible.

## Current status

This repository contains the backend foundation and core domain layer for personal finance aggregation, including:

- provider adapter contracts for banking integrations
- canonical finance models for accounts and transactions
- reconciliation logic for duplicates and transfer matching
- typed validation of provider payloads using Pydantic
- a concrete Enable Banking adapter that performs HTTP requests through an adapter contract
- tests covering normalization, validation, and duplicate-transfer detection

The project is not yet a complete production API surface, but the backend core is already structured around provider adapters, typed validation, and a domain-first architecture ready to be extended into a full service or HTTP layer.

## Tech stack

- Python 3.11+
- uv for dependency and environment management
- FastAPI and Uvicorn for HTTP/API readiness
- pytest for automated validation

## Prerequisites

- Python 3.11 or newer
- uv installed on the machine

Install uv if needed:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

or with pip:

```bash
python3 -m pip install --user uv
```

## Quick start

Clone the project and install dependencies:

```bash
cd /path/to/Spenny
uv sync --group dev
```

Activate the virtual environment if needed:

```bash
source .venv/bin/activate
```

Run the tests:

```bash
uv run pytest -q
```

## Project structure

```text
Spenny/
├── app/
│   ├── __init__.py
│   ├── adapters.py
│   ├── models.py
│   ├── ports.py
│   └── services.py
├── openspec/
│   ├── changes/
│   ├── config.yaml
│   └── specs/
├── tests/
│   └── test_finance_backend.py
├── .venv/
├── pyproject.toml
├── uv.lock
├── README.md
└── requirements.txt
```

### Key modules

- `app/ports.py`: banking provider abstraction and shared adapter contract
- `app/adapters.py`: concrete integrations for Fineco, Postepay, and Enable Banking
- `app/models.py`: canonical account and transaction data models
- `app/services.py`: aggregation and reconciliation orchestration
- `tests/test_finance_backend.py`: behavioral validation for the core backend logic

## Architecture principles

### 1. Domain-first design

The finance domain owns the business rules and data model. It is separated from integration and storage concerns so rules do not change just because the transport or persistence layer changes.

### 2. Ports and adapters

The backend uses a port-based abstraction for banking providers. Each provider adapter exposes the same contract for accounts and transactions, even when the underlying source APIs differ.

### 3. Technology-agnostic persistence and output

No part of the core domain logic is hard-coded to:

- email delivery
- file exports
- relational databases
- spreadsheets
- a specific messaging queue or transport layer

Instead, this layer is designed to be consumed by whichever output or persistence mechanism is chosen later.

### 4. Security and maintainability

The architecture includes explicit considerations for:

- secure secret handling
- auditability and observability
- idempotent sync behavior
- modular provider onboarding
- maintainable rules for reconciliation and anomalies

## Supported providers

The current backend model is designed for:

- Fineco
- Postepay
- Enable Banking

These providers are represented as adapters with a common contract. The Enable Banking integration is implemented as an HTTP-based adapter that calls the provider API and maps the result into the normalized finance model. The project is structured so more banking sources can be added later without changing the core service logic.

## Example usage

```python
from app.adapters import EnableBankingProviderAdapter, FinecoProviderAdapter, PostepayProviderAdapter
from app.services import FinanceAggregationService

fineco = FinecoProviderAdapter(
    accounts=[{"id": "fineco-1", "owner": "Alice", "type": "checking", "currency": "EUR", "available_balance": 2500.0}],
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
    accounts=[{"id": "postepay-1", "owner": "Alice", "type": "wallet", "currency": "EUR", "available_balance": 300.0}],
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
    api_key="your-enablebanking-token",
    base_url="https://api.enablebanking.com",
)

service = FinanceAggregationService([fineco, postepay, enable])
result = service.sync_all()

print(result["transactions"])
print(result["reconciliation"])
```

## Validation

The current suite validates:

- provider normalization into a common account and transaction model
- Pydantic validation of malformed provider payloads
- duplicate detection and idempotency behavior
- transfer matching and reconciliation output
- domain logic independence from output or persistence concerns
- adapter-based interaction with a mocked Enable Banking HTTP flow

Run all tests:

```bash
uv run pytest -q
```

## OpenSpec workflow

This repository includes an OpenSpec change directory under `openspec/changes/` for planning and design artifacts. The current planning documents describe the banking aggregation backend and implementation direction.

## Missing points and next steps

The project is still in the backend foundation stage, but it already includes a realistic adapter-driven architecture. The most important next steps are:

1. add a real HTTP API layer with FastAPI routes
2. define storage and output adapters for the chosen persistence/export strategy
3. add environment-based secret management for provider credentials
4. map the actual Enable Banking API payload schema to the adapter contract and validate it against live responses
5. expand reconciliation rules and operational monitoring dashboards
6. add integration tests for provider-specific edge cases and live API responses

## Contributing

- Use uv for local dependency management
- Keep the domain layer independent from infrastructure and transport concerns
- Prefer explicit contracts and small, maintainable abstractions
- Add tests for any new financial rule or integration behavior

## Notes

- `requirements.txt` is kept for compatibility but the preferred workflow is `uv` via `pyproject.toml`.
- The project is intentionally designed so data can be routed to a database, file, email, spreadsheet, or another output without changing the core financial logic.
- Enable Banking is integrated as an adapter-driven provider and is not yet a full production-grade deployment with live secrets, production auth flows, or persistent storage attached.

