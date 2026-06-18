---
name: fsd-to-tsd
description: Translate a Functional Specification Document (.docx) into a Technical Specification Document (.docx) following the canonical TSD template in docs/conventions/tsd-template.md. Triggers - "write a TSD from this FSD", "technical spec from FSD", "TSD for the loyalty FSD", "turn this FSD into a TSD", "create the TSD".
location: project
inputs:
  - fsd_path: path to an FSD .docx under docs/specs/ (default - most recent FSD-*.docx)
  - feature_slug: optional kebab-case slug override (defaults to the slug parsed from the FSD filename)
outputs:
  - TSD .docx under docs/specs/TSD-<slug>-<yyyy-mm-dd>.docx
---

## When to use

Use this skill when the user wants to convert a finalized (or near-final) FSD
into a Technical Specification Document grounded in the actual codebase. This
is stage 2 of the spec chain (transcript -> FSD -> TSD -> AzDO).

Trigger phrases:

1. "write a TSD from this FSD"
2. "technical spec from FSD"
3. "TSD for the loyalty FSD"
4. "turn this FSD into a TSD"
5. "create the TSD"

## When NOT to use

- If no FSD exists yet, hand off to the `transcript-to-fsd` skill.
- If the user wants only a design sketch or a whiteboard discussion, do not
  produce a TSD. Offer to draft an architecture note in `docs/architecture.md`
  instead.
- If the user wants Azure DevOps work items, hand off to `tsd-to-azdo`. The
  TSD must exist first.
- If the FSD is in a state earlier than `Draft` (e.g., still notes), stop and
  ask the user to finalize the FSD first.

## Required inputs and prompts

- `fsd_path`: a `.docx` under `docs/specs/`. Default selection rule: the most
  recently modified file matching `docs/specs/FSD-*.docx`. If multiple FSDs
  share the same most-recent timestamp, or if more than one FSD was modified
  in the last 24 hours, list them and ask the user which one to use via
  `ask_user`.
- `feature_slug` (optional): defaults to the slug parsed from the FSD filename
  (e.g., `FSD-loyalty-rewards-2026-06-10.docx` -> `loyalty-rewards`). Override
  only when the TSD covers a renamed or rescoped feature.

Compute the date stamp as `date +%Y-%m-%d` in the host timezone unless the
user specifies a different date.

## Context the skill must read first

Read these in full before drafting anything.

1. `docs/conventions/tsd-template.md`. The TSD's section structure is fixed.
   Do not deviate.
2. `docs/architecture.md`. This is the source of truth for current
   architecture. Use it to identify affected components, data flows, eventing,
   and deployment topology.
3. The FSD .docx itself. Extract its text using `python-docx`:

   ```python
   from docx import Document

   d = Document(path)
   text = "\n".join(p.text for p in d.paragraphs)

   for table in d.tables:
       for row in table.rows:
           cells = [c.text for c in row.cells]
           print(" | ".join(cells))
   ```

   Paragraph order in `d.paragraphs` matches reading order. Tables are not
   inlined into `d.paragraphs`; iterate `d.tables` separately. The
   traceability table and the functional requirements table both live in
   `d.tables`. Match cells by column header text rather than by index;
   template revisions can shift columns.

4. Skim the codebase for the components most likely affected by the feature:

   - `apps/api/src/db/schema.sql` (current relational schema).
   - `apps/api/src/services/pricing.ts` (pricing engine; loyalty redemption
     interacts with it).
   - `apps/api/src/routes/checkout.ts` (checkout flow; accrual and redemption
     hook here).
   - `apps/api/src/events/bus.ts` (event bus contracts; loyalty publishes and
     subscribes to order events).
   - `apps/web/src/pages/Checkout.tsx` (UI surface for redemption).
   - `apps/web/src/pages/Account.tsx` (UI surface for balance and tier).
   - `grep -rn "TODO(loyalty)" apps packages` to find pre-staged hooks.

   Capture file paths and approximate line ranges for the TSD's "Affected
   Components" section.

## Translation procedure

### Step 1 - FR mapping

Extract every `FR-###` from the FSD's functional requirements table. For each,
decide which TSD section it lands in. Maintain a `linked_frs` array on every
TSD section that owns at least one FR.

Every FR must be linked to at least one TSD section. The script validates
this; do not skip it. If an FR has no technical implication (rare), link it to
the section "Out of Technical Scope" with a brief justification.

### Step 2 - data model deltas

Propose schema changes as additive Postgres DDL. No destructive changes in the
TSD. Only `ALTER TABLE ... ADD COLUMN`, `CREATE TABLE`, `CREATE INDEX`,
`CREATE TYPE`. Backfills are described separately as one-shot scripts;
column-drop or column-rename is forbidden in this TSD.

Reference existing tables by name (`orders`, `customers`, `order_items`,
`pricing_rules`) and define foreign keys back to them.

Example skeleton for the loyalty feature:

```sql
CREATE TABLE loyalty_accounts (
  customer_id     uuid PRIMARY KEY REFERENCES customers(id),
  balance_points  bigint NOT NULL DEFAULT 0 CHECK (balance_points >= 0),
  tier            text   NOT NULL DEFAULT 'Silver',
  tier_since      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE loyalty_ledger (
  id           bigserial PRIMARY KEY,
  customer_id  uuid NOT NULL REFERENCES loyalty_accounts(customer_id),
  order_id     uuid REFERENCES orders(id),
  delta_points bigint NOT NULL,
  reason       text   NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX loyalty_ledger_customer_created_idx
  ON loyalty_ledger (customer_id, created_at DESC);

CREATE TABLE loyalty_tiers (
  tier             text PRIMARY KEY,
  min_rolling_spend numeric(12,2) NOT NULL,
  earn_multiplier   numeric(4,2)  NOT NULL DEFAULT 1.00
);
```

### Step 3 - API contract changes

For every endpoint added or modified, supply a TypeScript interface for the
request and response. Use zod-style names where it helps reviewers, but the
TSD records the wire contract, not the validator.

```ts
interface RedeemPointsRequest {
  customerId: string;
  cartId: string;
  points: number;
}

interface RedeemPointsResponse {
  cartId: string;
  pointsApplied: number;
  discountUsd: number;
  remainingBalance: number;
}
```

For every endpoint, list: method + path, auth requirement, idempotency key
behavior, error codes (use existing platform conventions), and rate limits.

### Step 4 - diagrams

Author at least one Mermaid `flowchart` block under High-Level Design and at
least one Mermaid `sequenceDiagram` block under Sequence Diagrams. The helper
script renders these as fenced code blocks with language `mermaid` and does
not validate them; correctness is your responsibility.

```mermaid
flowchart LR
  Checkout -->|orderCompleted event| LoyaltyService
  LoyaltyService --> LedgerDB[(loyalty_ledger)]
  LoyaltyService --> AccountsDB[(loyalty_accounts)]
  Account[Account UI] -->|GET /loyalty/account| LoyaltyService
```

```mermaid
sequenceDiagram
  participant U as Shopper
  participant W as Web
  participant API as Checkout API
  participant L as Loyalty Service
  U->>W: Apply 500 points
  W->>API: POST /loyalty/redemptions
  API->>L: redeem(customerId, cartId, 500)
  L-->>API: { discountUsd: 5.00, remainingBalance: 1200 }
  API-->>W: 200 OK
  W-->>U: Show updated cart total
```

### Step 5 - cross-cutting concerns

Every TSD must cover:

- **Security and privacy**: authn/authz model, GDPR data subject rights for
  loyalty data (access, deletion, export), retention windows, audit logging.
- **Performance**: caching strategy, hot indices, expected QPS, p95 budgets.
- **Observability**: new metrics (counters, histograms), log fields, traces.
- **Feature flag rollout**: flag name, default state, kill-switch behavior,
  staged rollout plan.
- **Test plan**: at least one entry each for unit, integration, e2e. Include
  concrete test cases (e.g., "Given a refunded order, when the refund
  webhook fires, then the corresponding ledger entry is reversed within 60
  seconds.").

### Step 6 - JSON spec construction

Build the JSON object that `scripts/generate-tsd.py` consumes. Read the
docstring at the top of `scripts/generate-tsd.py` for the authoritative
schema. The shape looks roughly like this:

```json
{
  "feature_slug": "loyalty-rewards",
  "title": "Loyalty and Rewards - Technical Spec",
  "status": "Draft",
  "linked_fsd": "docs/specs/FSD-loyalty-rewards-2026-06-10.docx",
  "linked_frs": ["FR-001", "FR-002", "FR-003", "NFR-001"],
  "affected_components": [
    {"path": "apps/api/src/routes/checkout.ts", "change": "Add /loyalty/redemptions handler"},
    {"path": "apps/api/src/services/pricing.ts", "change": "Apply loyalty discount before tax"}
  ],
  "data_model": {
    "ddl": "CREATE TABLE loyalty_accounts ( ... );",
    "notes": ["No destructive changes.", "Indices added for ledger reads."]
  },
  "api_contracts": [
    {"method": "POST", "path": "/loyalty/redemptions",
     "request_ts": "interface RedeemPointsRequest { ... }",
     "response_ts": "interface RedeemPointsResponse { ... }",
     "errors": ["INSUFFICIENT_POINTS", "CART_NOT_FOUND"]}
  ],
  "events": [
    {"name": "loyalty.points.credited", "schema_ts": "interface PointsCredited { ... }"}
  ],
  "diagrams": {
    "hld_mermaid": ["flowchart LR\n ..."],
    "sequence_mermaid": ["sequenceDiagram\n ..."]
  },
  "security_privacy": {"gdpr": "...", "authz": "..."},
  "performance": {"budgets": ["GET /loyalty/account p95 < 150 ms"], "caching": "..."},
  "observability": {"metrics": ["loyalty_points_credited_total"], "logs": ["..."]},
  "feature_flags": [{"name": "loyalty.enabled", "default": false}],
  "test_plan": {
    "unit": ["Pricing engine applies redemption discount before tax."],
    "integration": ["Order completion webhook credits ledger and balance."],
    "e2e": ["Shopper redeems 500 points at checkout and sees updated total."]
  },
  "rollout_plan": ["Deploy behind flag.", "Enable for 5% cohort.", "Ramp 25/50/100."],
  "traceability": [
    {"fr_id": "FR-001", "tsd_section": "Eventing"},
    {"fr_id": "FR-002", "tsd_section": "API Contracts"}
  ]
}
```

### Step 7 - generate the .docx

```bash
python3 scripts/generate-tsd.py \
  --input - \
  --output "docs/specs/TSD-${SLUG}-$(date +%Y-%m-%d).docx" \
  < ./.tsd-spec.json
rm ./.tsd-spec.json
```

Report the absolute path of the generated file on success.

## Output checklist

- Every FR-### in the FSD appears in `linked_frs` AND in `traceability`.
- `data_model.ddl` is valid Postgres and contains only additive statements
  (`ALTER TABLE ADD COLUMN`, `CREATE TABLE`, `CREATE INDEX`, `CREATE TYPE`).
- At least one Mermaid block under HLD and at least one under sequence
  diagrams.
- Test plan has at least one unit, one integration, and one e2e entry, each
  written as a concrete case (Given/When/Then or equivalent).
- `feature_flags` has at least one entry; default is `false`.
- `rollout_plan` is non-empty.

## Examples

Sketch of FR-to-section mapping for the loyalty feature:

| FR id  | TSD section                                  |
|--------|----------------------------------------------|
| FR-001 | Eventing (orderCompleted -> credit ledger)   |
| FR-002 | API Contracts (`POST /loyalty/redemptions`)  |
| FR-003 | Data Model (`loyalty_tiers` + materialized rolling spend) |
| NFR-001| Performance (cache layer for `GET /loyalty/account`) |

Sketch of API endpoints introduced:

- `POST /loyalty/redemptions` - apply points to a cart.
- `DELETE /loyalty/redemptions/:cartId` - remove an applied redemption.
- `GET /loyalty/account` - balance, tier, recent ledger.
- `POST /internal/loyalty/adjustments` - CS-only, requires `loyalty:admin`.

Sketch of schema additions: `loyalty_accounts`, `loyalty_ledger`,
`loyalty_tiers`, plus a materialized view `loyalty_rolling_spend_12mo`.

## Failure modes

- **`generate-tsd.py` reports unmapped FR**: the FR was in the FSD but not in
  `linked_frs`. Fix the JSON; do not edit the FSD.
- **`generate-tsd.py` reports DDL containing destructive statements**: rewrite
  the migration as additive. If a destructive change is genuinely required,
  document it as a follow-up task in the TSD body and gate it behind a
  separate spec.
- **`python-docx` cannot open the FSD**: confirm the file is a real .docx (not
  renamed .doc). If the FSD is corrupted, regenerate it from the JSON via
  `transcript-to-fsd` rather than patching in place.
- **No `// TODO(loyalty)` markers found**: that is fine; not every feature has
  pre-staged hooks. Note it in "Affected Components" and continue.
- **Conflicting names with existing tables**: surface to the user. Do not
  silently rename; the FSD's vocabulary is part of the contract.

Never produce a TSD that contradicts `docs/architecture.md` without flagging
the deviation in a dedicated "Architecture Deviations" subsection.
