# Technical Specification Document (TSD) Template

This is the canonical TSD template. The `fsd-to-tsd` skill MUST follow this structure exactly. Section numbers, headings, table columns, fenced code block languages, and Mermaid block requirements are not optional. If a section has no content, include the heading and write `None.`.

---

## Title Block

| Field        | Value                                                                |
| ------------ | -------------------------------------------------------------------- |
| Feature Name | <human-readable feature name>                                        |
| Document ID  | TSD-<feature-slug>-<yyyy-mm-dd>                                      |
| Version      | 0.1                                                                  |
| Author       | <name, role>                                                         |
| Status       | Draft \| Review \| Approved                                          |
| Linked FSD   | <relative path to FSD .docx or .md>, Document ID: FSD-<slug>-<date>  |

## 1. Summary

One paragraph. What is being built, in technical terms, and how it fits into the existing system.

## 2. Goals and Non-Goals

- Goals: bulleted, technical, testable.
- Non-Goals: bulleted, explicit. State things readers will reasonably assume are in scope but are not.

## 3. Linked Functional Requirements

| FR ID  | FR Summary | TSD Section(s) |
| ------ | ---------- | -------------- |
| FR-001 |            | 4, 7.1         |

Every FR-### from the linked FSD MUST appear in this table. If an FR is not addressed by this TSD, list it with TSD Section `Not addressed` and explain why in Section 15.

## 4. High-Level Design

Prose describing the components, their responsibilities, and how data flows between them. This section MUST contain at least one Mermaid `flowchart` diagram showing the new components and how they integrate with existing architecture.

```mermaid
flowchart LR
  Client[Web client] --> API[apps/api]
  API --> NewModule[apps/api/src/modules/<feature>]
  NewModule --> DB[(Postgres: <schema>)]
  NewModule --> Cache[(Redis)]
  NewModule --> Bus{{eventBus}}
```

## 5. Affected Components

| Component | Path | Change Type | Summary |
| --------- | ---- | ----------- | ------- |
|           |      | New \| Modified |     |

## 6. Data Model Changes

### 6.1 New Tables and Columns

```sql
-- Example
CREATE TABLE loyalty.accounts (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES identity.users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

All DDL MUST be fenced as ```sql. Include indices, constraints, and foreign keys.

### 6.2 Migrations

Named, ordered, one per logical change. Use the `node-pg-migrate` naming convention `YYYYMMDDHHMMSS_<slug>.ts`.

1. `20250215120000_create-loyalty-accounts.ts`
2. `20250215120100_create-loyalty-ledger.ts`

### 6.3 Backfill Strategy

Describe how existing data is populated. Include: source of truth, batch size, ordering, idempotency, expected runtime, rollback plan. If no backfill is required, state `No backfill required.` and justify.

## 7. API Contract Changes

For each new or changed endpoint, include all of the following subsections. Repeat the block per endpoint.

### 7.<n> <Method> <Path>

- Method and Path: `POST /api/v1/loyalty/accounts`
- Auth: <None \| JWT (role) \| Service token>
- Request schema:

```ts
interface CreateLoyaltyAccountRequest {
  userId: string;
}
```

- Response schema:

```ts
interface CreateLoyaltyAccountResponse {
  id: string;
  userId: string;
  createdAt: string;
}
```

- Error codes: list each as `HTTP <code> <ErrorCode>: <when>`.
- Rate limits: <requests per window, key>.
- Linked FR: `FR-###` (one or more).

## 8. Sequence Diagrams

This section MUST contain at least one Mermaid `sequenceDiagram` block per primary flow (e.g., happy path, key error path).

```mermaid
sequenceDiagram
  participant Web
  participant API
  participant DB as Postgres
  participant Bus as eventBus
  Web->>API: POST /api/v1/<endpoint>
  API->>DB: INSERT ...
  DB-->>API: row
  API->>Bus: publish <event>
  API-->>Web: 201 Created
```

## 9. Eventing

List every event this feature publishes or consumes.

- Published:
  - `<event.name>`: trigger, ordering guarantees, payload schema.
- Consumed:
  - `<event.name>`: handler, idempotency strategy, failure handling.

Include payload schemas as TypeScript interfaces in fenced ```ts blocks.

## 10. Security and Privacy

- Threat model bullets (STRIDE-flavoured): one bullet per Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.
- PII handling: list every PII field touched, where it is stored, how it is encrypted at rest and in transit, retention period.
- GDPR notes: how export and deletion requests are satisfied for data introduced by this feature.
- Auth requirements: required roles, scopes, and any cross-tenant isolation rules.

## 11. Performance and Scalability

- Expected load: peak RPS, average RPS, peak concurrent users, payload sizes.
- Caching strategy: keys, TTLs, invalidation triggers.
- Indices: list each new index with rationale and expected query.
- Capacity headroom: stated as a multiple of expected peak.

## 12. Observability

- Logs: list new log events with level, message template, and structured fields.
- Metrics: list new metrics with name, type (counter, gauge, histogram), unit, and dimensions.
- Traces: spans added, parent relationships, attributes.
- Alerts: list each alert with condition, threshold, severity, and runbook link.

## 13. Feature Flags and Rollout

- Flag names: `<feature>.<capability>`, default value, owner.
- Rollout phases: internal, 1 percent, 10 percent, 50 percent, 100 percent. Include entry and exit criteria for each phase.
- Kill switch: name, scope, expected effect.

## 14. Test Plan

- Unit tests: scope and target coverage (state target as a percentage).
- Integration tests: scope, fixtures, target coverage.
- End-to-end tests: critical user journeys covered.
- Load tests: scenarios, tools, pass criteria.
- Coverage targets MUST be stated explicitly per layer.

## 15. Backward Compatibility and Migration Risks

- Compatibility: existing clients, existing data, existing events.
- Migration risks: enumerate, with mitigation and rollback steps.
- Any FR from Section 3 listed as `Not addressed` MUST be justified here.

## 16. Open Technical Questions

| ID     | Question | Owner |
| ------ | -------- | ----- |
| TQ-001 |          |       |

- ID format: `TQ-###`.

## 17. Traceability

| FR ID  | TSD Section | Test case IDs |
| ------ | ----------- | ------------- |
| FR-001 | 7.1, 8      | TC-001, TC-002|

Every FR ID listed in Section 3 (excluding those marked `Not addressed`) MUST appear here, mapped to at least one TSD section and at least one test case ID.

## 18. Approvals

| Role               | Name | Signature | Date |
| ------------------ | ---- | --------- | ---- |
| Engineering lead   |      |           |      |
| Tech lead (feature)|      |           |      |
| Security reviewer  |      |           |      |
| SRE / Ops reviewer |      |           |      |
| Product owner      |      |           |      |

---

## Conventions

These rules are enforced by the `fsd-to-tsd` skill and by review.

- Every TSD MUST contain at least one Mermaid `flowchart` diagram in Section 4.
- Every TSD MUST contain at least one Mermaid `sequenceDiagram` block in Section 8.
- All SQL DDL MUST be fenced as ```sql. All TypeScript interfaces MUST be fenced as ```ts.
- ID formats: `TQ-###` for open technical questions, `TC-###` for test cases referenced in Section 17.
- Status enum (title block): `Draft`, `Review`, `Approved`.
- File naming: `TSD-<feature-slug>-<yyyy-mm-dd>.docx`. Slug is lowercase, hyphen-separated, no spaces, no underscores. The slug MUST match the linked FSD's slug.
- Location: `docs/specs/`.
- The Linked FSD field in the title block MUST reference an existing FSD by both path and Document ID.
- Every FR-### from the linked FSD MUST appear in Section 3 and (unless marked `Not addressed`) in Section 17.
- Endpoints in Section 7 MUST list at least one `FR-###` in their Linked FR field.
