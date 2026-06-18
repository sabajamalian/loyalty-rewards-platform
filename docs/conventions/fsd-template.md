# Functional Specification Document (FSD) Template

This is the canonical FSD template. The `transcript-to-fsd` skill MUST follow this structure exactly. Section numbers, headings, table columns, and ID formats are not optional. If a section has no content for a given feature, include the heading and write `None.` rather than omitting it.

---

## Title Block

| Field            | Value                                              |
| ---------------- | -------------------------------------------------- |
| Feature Name     | <human-readable feature name>                      |
| Document ID      | FSD-<feature-slug>-<yyyy-mm-dd>                    |
| Version          | 0.1                                                |
| Author           | <name, role>                                       |
| Status           | Draft \| Review \| Approved                        |
| Source Meeting   | <relative path to transcript, e.g. `docs/transcripts/2025-02-03-loyalty-kickoff.md`> |

## 1. Executive Summary

3 to 5 sentences. State what the feature is, who it is for, why we are building it now, and the single most important success criterion. No marketing language. No implementation detail.

## 2. Business Goals and Success Metrics

Bulleted list. Every metric MUST be measurable, with a baseline (or "TBD") and a target.

- Goal: <goal statement>
  - Metric: <metric name>
  - Baseline: <number or "TBD">
  - Target: <number with unit and time window>
  - Measurement source: <system or query>

## 3. Stakeholders and Roles

| Name | Role | Responsibility |
| ---- | ---- | -------------- |
|      |      |                |

Roles SHOULD include at minimum: Product owner, Engineering lead, Design lead, QA lead, Data owner, Compliance contact.

## 4. Scope

### 4.1 In Scope

- <bullet>

### 4.2 Out of Scope

- <bullet>

Anything not listed in 4.1 is out of scope by default; 4.2 is for items that are likely to be assumed in scope and must be explicitly excluded.

## 5. User Personas

One short paragraph per persona. Cover: who they are, their primary goal with this feature, and one constraint or frustration that shapes the design.

## 6. User Stories

| ID     | As a   | I want | So that | Priority |
| ------ | ------ | ------ | ------- | -------- |
| US-001 |        |        |         | Must     |

- ID format: `US-###`, zero-padded, sequential, never reused.
- Priority uses MoSCoW: `Must`, `Should`, `Could`, `Won't`.

## 7. Functional Requirements

| ID     | Requirement | Related US | Priority | Acceptance Criteria |
| ------ | ----------- | ---------- | -------- | ------------------- |
| FR-001 |             | US-001     | Must     | Given/When/Then     |

- ID format: `FR-###`, zero-padded, sequential, never reused.
- Acceptance criteria MUST use Given/When/Then. Multiple criteria are allowed; separate with a blank line inside the cell.
- Every FR MUST appear in Section 14 (Traceability).

## 8. Non-Functional Requirements

| ID      | Category | Requirement | Measure |
| ------- | -------- | ----------- | ------- |
| NFR-001 |          |             |         |

- Category MUST be one of: `Performance`, `Security`, `Privacy`, `Accessibility`, `Reliability`, `Compliance`.
- Measure MUST be objectively testable (number, threshold, standard reference).

## 9. Business Rules

Numbered list. Each rule is a single declarative sentence that constrains behaviour regardless of UI or implementation.

1. <rule>
2. <rule>

## 10. Assumptions

Bulleted list. State what is taken as true without verification. If an assumption is later invalidated, it becomes a change request.

## 11. Dependencies

- Internal systems: <bullet list of repos, modules, schemas, or teams>
- External: <bullet list of third-party services, vendors, contracts>

## 12. Open Questions

| ID     | Question | Owner | Needed By |
| ------ | -------- | ----- | --------- |
| OQ-001 |          |       |           |

- ID format: `OQ-###`.

## 13. Risks

| ID    | Risk | Impact | Likelihood | Mitigation |
| ----- | ---- | ------ | ---------- | ---------- |
| R-001 |      | High \| Medium \| Low | High \| Medium \| Low |   |

## 14. Traceability

| FR ID  | Source quote from transcript | Speaker | Approx. timestamp |
| ------ | ---------------------------- | ------- | ----------------- |
| FR-001 | "..."                        |         | 00:12:34          |

Every `FR-###` from Section 7 MUST appear in this table at least once. Quotes MUST be verbatim from the transcript identified in the title block.

## 15. Approvals

| Role            | Name | Signature | Date |
| --------------- | ---- | --------- | ---- |
| Product owner   |      |           |      |
| Engineering lead|      |           |      |
| Design lead     |      |           |      |
| QA lead         |      |           |      |
| Compliance      |      |           |      |

---

## Conventions

These rules are enforced by the `transcript-to-fsd` skill and by review.

- ID formats:
  - User stories: `US-###`
  - Functional requirements: `FR-###`
  - Non-functional requirements: `NFR-###`
  - Open questions: `OQ-###`
  - Risks: `R-###`
- IDs are zero-padded to three digits, sequential per document, and never reused.
- MoSCoW values: `Must`, `Should`, `Could`, `Won't`. No other values are permitted in the User Stories priority column.
- Priority enum (Functional Requirements): `Must`, `Should`, `Could`, `Won't`. Same set as MoSCoW.
- Status enum (title block): `Draft`, `Review`, `Approved`. No other values.
- File naming: `FSD-<feature-slug>-<yyyy-mm-dd>.docx`. The slug is lowercase, hyphen-separated, no spaces, no underscores.
- Location: `docs/specs/`.
- Every FR-### in Section 7 MUST appear in the Section 14 Traceability table. An FSD with unmapped FRs is invalid.
- Acceptance criteria MUST be written as Given/When/Then.
- Source quotes in Section 14 MUST be verbatim and attributable to a speaker and timestamp from the transcript referenced in the title block.
