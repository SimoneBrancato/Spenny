## Context

See proposal.md for the motivation and scope. This design focuses on the backend architecture needed to connect multiple financial providers while keeping the domain model independent from the transport and storage technologies chosen later.

## Goals / Non-Goals

**Goals:**
- Build a backend architecture for secure personal finance aggregation.
- Support multiple providers through a common integration abstraction.
- Normalize account and transaction data into a reusable, provider-agnostic model.
- Reconcile movements and highlight inconsistent or duplicate records.
- Keep the core logic decoupled from email, file, database, or spreadsheet delivery pathways.

**Non-Goals:**
- Delivering a specific UI or client application.
- Binding the system to a single persistence technology.
- Hard-coding provider-specific business logic into downstream storage or export components.
- Providing a final accounting or tax engine beyond the core data and reconciliation pipeline.

## Decisions

### 1. Use ports and adapters around the finance domain
The core backend will separate domain logic from external systems using ports and adapters. Provider integrations, persistence implementations, and delivery channels will all sit outside the core domain. This protects the system from being coupled to a specific database, file format, or messaging approach while preserving a maintainable domain model.

Alternatives considered:
- Directly embedding provider and storage logic into the same service layer.
- Requiring all data to be loaded into a single fixed database or file format.

Why this choice:
- It keeps the business rules stable even as the data pipeline evolves.
- It allows independent testing of domain behavior.
- It supports future banks and integration styles without large refactors.

### 2. Define a canonical finance model
The backend will use a canonical representation for accounts, transactions, balances, and reconciliation state. Provider adapters will translate each source payload into this format before any domain rules execute.

Alternatives considered:
- Reusing provider-specific models everywhere.
- Building separate rules per banking system.

Why this choice:
- It reduces duplication and makes validation easier.
- It centralizes rules for duplicate detection and reconciliation.
- It allows different providers to coexist under one business contract.

### 3. Use Pydantic validation at provider boundaries
Incoming provider payloads will be validated with Pydantic models before they are converted into the canonical finance model. This ensures malformed data is rejected early, common constraints are enforced consistently, and the domain layer remains focused on business rules instead of raw payload cleanup.

Alternatives considered:
- Validating data only in downstream service code.
- Accepting unstructured dictionaries throughout the domain.

Why this choice:
- It improves reliability and reduces invalid state transitions.
- It makes provider integration contracts explicit and easier to extend.
- It keeps the backend maintainable as more banks or aggregators are added.

### 4. Introduce explicit reconciliation and anomaly handling
The system will distinguish between matched transfers, duplicate events, and unresolved anomalies. Reconciliation will not be a hidden side effect of ingestion; it will be a structured domain workflow with clear outputs and error states.

Alternatives considered:
- Accepting all ingested records without validation.
- Treating every mismatch as a hard failure.

Why this choice:
- Financial data quality matters, and inconsistencies need traceable handling.
- The backend can safely surface anomalies without blocking unrelated data processing.

### 4. Keep security and observability as first-class concerns
Credentials and tokens will be managed through secret-safe mechanisms. Logging and diagnostics will be structured to avoid leaking sensitive information while still supporting investigation and operational monitoring.

Alternatives considered:
- Plain-text secrets in configuration.
- Verbose logging of raw financial payloads.

Why this choice:
- It reduces operational risk and supports maintainable debugging.
- It aligns with secure backend practices for financial integrations.

## Risks / Trade-offs

- [Provider variability] → Mitigation: normalize at the adapter boundary and enforce a common contract at the domain layer.
- [Duplicate detection complexity] → Mitigation: define deterministic matching keys and reconciliation policies.
- [Operational failure handling] → Mitigation: separate partial data recovery from full ingestion failure and provide retry semantics.
- [Security exposure] → Mitigation: rely on secret managers, redact logs, and implement least-privilege access.
- [Architecture over-engineering] → Mitigation: keep the interface boundaries simple and domain-focused, avoiding premature abstraction beyond the concrete banking use cases.

## Migration Plan

1. Add the domain model and adapter boundary first.
2. Implement provider adapters for Fineco and Postepay, then Enable Banking.
3. Add reconciliation and anomaly reporting behind the domain services.
4. Connect the domain layer to a storage or output adapter only after the core rules are validated.
5. Roll out provider integration gradually with monitoring hooks and rollback capabilities for each adapter.

## Open Questions

- Which provider credentials and refresh flows will be supported by the deployment environment and secret manager?
- What exact reconciliation policies are required for duplicates, transfer matching, and anomaly prioritization?
- Will the first implementation target a single persistence or output adapter, or remain fully abstract from the start?
