---
name: tsd-to-azdo
description: Decompose a Technical Specification Document (.docx) into an Azure DevOps work item plan (Epics, Features, Stories, Tasks) distributed across sprints, with a confirmation-gated dry-run/apply flow. Triggers - "create work items from the TSD", "build the sprint plan from the TSD", "load this TSD into Azure DevOps", "turn the TSD into AzDO Epics", "plan sprints from the TSD".
location: project
inputs:
  - tsd_path: path to a TSD .docx under docs/specs/ (default - most recent TSD-*.docx)
  - azdo_org_url, project, iteration_root, area_path, cadence, velocity, auth - prompted at runtime
outputs:
  - docs/specs/azdo-plan-<yyyy-mm-dd>.json (the proposed work item tree)
  - docs/specs/azdo-result-<yyyy-mm-dd>.json (apply log, when --apply succeeds)
---

## When to use

Use this skill when a TSD is approved and the user wants to seed Azure DevOps
with the corresponding Epics, Features, User Stories, Tasks, and Iterations.
This is stage 3 of the spec chain (transcript -> FSD -> TSD -> AzDO).

Trigger phrases:

1. "create work items from the TSD"
2. "build the sprint plan from the TSD"
3. "load this TSD into Azure DevOps"
4. "turn the TSD into AzDO Epics"
5. "plan sprints from the TSD"

## When NOT to use

- If no TSD exists yet, hand off to `fsd-to-tsd`. Do not generate work items
  from an FSD directly; the granularity is wrong and traceability breaks.
- If the user wants only Epic-level items (no Stories or Tasks), still run the
  full decomposition but ask whether to apply only the top two levels.
- If the user wants a non-AzDO tracker (Jira, Linear, GitHub Projects), stop.
  This skill is AzDO-specific; do not improvise an adapter.
- If credentials are not available and the user cannot supply them, run only
  the dry-run path and stop before `--apply`.

## Required inputs and prompts

The skill requires a TSD path plus several runtime parameters. Never hardcode
the runtime parameters in the repo; always prompt the user.

### TSD selection

- `tsd_path`: a `.docx` under `docs/specs/`. Default selection rule: most
  recently modified `docs/specs/TSD-*.docx`. If multiple TSDs were modified
  recently, list them and ask via `ask_user`.

### Runtime prompts

Prompt the user for each of the following before doing any work. Use
`ask_user` (or the platform-equivalent prompt) and validate inputs.

1. **Azure DevOps org URL**, e.g. `https://dev.azure.com/contoso`. Validate
   that it parses as a URL and ends with the org segment.
2. **Project name**, e.g. `Commerce`.
3. **Iteration root path**, e.g. `Contoso\Loyalty`. This is the parent under
   which sprint iterations will be created or referenced.
4. **Area path**, e.g. `Contoso\Commerce\Loyalty`.
5. **Sprint cadence**: length in weeks. Default `2`.
6. **Sprint count**: how many sprints to plan. Default `4`.
7. **Team velocity**: story points per sprint. Default `25`.
8. **Auth method**:
   - PAT environment variable name (default `AZDO_PAT`), or
   - `az` CLI fallback. If the user picks `az`, instruct them to run
     `az login` and `az devops configure --defaults organization=<URL>
     project=<NAME>` before continuing.

Print the collected parameters back to the user and ask for a single
confirmation before proceeding.

## Procedure

### Step 1 - read the TSD

Use `python-docx` to extract the TSD text and tables:

```python
from docx import Document

d = Document(tsd_path)
paragraphs = [p.text for p in d.paragraphs]
tables = [
  [[c.text for c in row.cells] for row in t.rows]
  for t in d.tables
]
```

Pull the following sections explicitly. Section headings are stable per the
TSD template.

- **Affected Components**: each entry seeds at least one Task.
- **API Changes**: each endpoint seeds a Story (or Task under a transport
  Feature).
- **Data Model**: each new table or index seeds a Task under a "Schema and
  Migrations" Feature.
- **Test Plan**: unit/integration/e2e entries seed Tasks under their parent
  Story.
- **Feature Flags**: each flag seeds a small Task under a "Rollout" Feature.
- **Linked FRs**: every FR id from the TSD must end up referenced by at least
  one Story (in the Story description, not just metadata).

### Step 2 - decompose into a hierarchy

Build a four-level hierarchy.

- **Epic** (one per major theme). For loyalty, expect roughly:
  - "Loyalty Rewards - Earn"
  - "Loyalty Rewards - Redemption"
  - "Loyalty Rewards - Tier Progression"
- **Feature** (cohesive deliverables under each Epic). Examples:
  - "Schema and Migrations"
  - "Earn API"
  - "Redemption Checkout Integration"
  - "Account UI"
  - "CS Adjustment Tooling"
  - "Rollout and Feature Flags"
- **User Story** (under a Feature). Format strictly:
  - Title: concise imperative.
  - Description: "As a `<persona>`, I want `<capability>`, so that
    `<outcome>`."
  - Acceptance criteria: bullet list, Given/When/Then where natural.
  - Story points: from the Fibonacci subset `1, 2, 3, 5, 8`. Anything that
    feels larger than 8 must be split into multiple stories.
  - Linked FR ids: list in the description footer.
- **Task** (under a Story). One Task per concrete engineering unit (write
  migration, implement handler, add zod schema, add metric, write e2e). Each
  Task has an hour estimate; default 4h if you cannot estimate.

### Step 3 - sprint distribution

Sort Stories by dependency order (schema before API, API before UI, UI before
e2e). Pack into sprints using a greedy first-fit strategy with the following
rules:

- Each sprint's total story points must fall within `0.8 * velocity` and
  `1.2 * velocity` (default 20 to 30 with velocity 25).
- A Story cannot be assigned to a sprint earlier than any Story it depends
  on.
- If the plan does not fit in `sprint_count` sprints, stop and tell the user
  how many additional sprints are needed; do not silently truncate.

Iteration naming: `<iteration_root>\Sprint <n>` (e.g.,
`Contoso\Loyalty\Sprint 1`). Sprint dates default to:

- Sprint 1 starts the next Monday in host timezone.
- Each subsequent sprint starts `cadence` weeks after the previous start.

### Step 4 - build the plan JSON

The plan JSON matches the schema documented at the top of
`scripts/azdo-apply.py`. The shape looks roughly like this:

```json
{
  "org_url": "https://dev.azure.com/contoso",
  "project": "Commerce",
  "area_path": "Contoso\\Commerce\\Loyalty",
  "iteration_root": "Contoso\\Loyalty",
  "iterations": [
    {"name": "Sprint 1", "start_date": "2026-06-15", "finish_date": "2026-06-26"},
    {"name": "Sprint 2", "start_date": "2026-06-29", "finish_date": "2026-07-10"}
  ],
  "epics": [
    {
      "title": "Loyalty Rewards - Earn",
      "description": "Implement points accrual on completed orders.",
      "linked_frs": ["FR-001"],
      "features": [
        {
          "title": "Schema and Migrations",
          "description": "Additive Postgres DDL for loyalty.",
          "stories": [
            {
              "title": "Create loyalty_accounts and loyalty_ledger tables",
              "description": "As a platform engineer, I want the loyalty schema in place, so that downstream services can read and write balances.\n\nLinked FRs: FR-001",
              "acceptance_criteria": [
                "Migration runs cleanly on a fresh DB.",
                "Migration is idempotent on re-apply.",
                "loyalty_ledger has an index on (customer_id, created_at DESC)."
              ],
              "story_points": 3,
              "iteration": "Sprint 1",
              "tasks": [
                {"title": "Author migration SQL", "hours": 2},
                {"title": "Run migration in dev and stage", "hours": 1},
                {"title": "Add schema docs to docs/architecture.md", "hours": 1}
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

Save the plan JSON to `docs/specs/azdo-plan-<yyyy-mm-dd>.json`.

### Step 5 - render the tree

Print the plan to the user as an indented tree. Show per-sprint point sums at
the bottom.

```text
Epic: Loyalty Rewards - Earn
  Feature: Schema and Migrations
    Story (3 pts, Sprint 1): Create loyalty_accounts and loyalty_ledger tables
      Task (2h): Author migration SQL
      Task (1h): Run migration in dev and stage
      Task (1h): Add schema docs to docs/architecture.md
  Feature: Earn API
    Story (5 pts, Sprint 2): Implement orderCompleted -> ledger credit
      Task (4h): ...

Per-sprint totals:
  Sprint 1: 22 pts (target 20 to 30)
  Sprint 2: 27 pts
  Sprint 3: 24 pts
  Sprint 4: 18 pts (under target; consider pulling forward Story X)
```

### Step 6 - confirmation gate

Ask the user to confirm the plan. Acceptable answers:

- `yes` or `approve`: proceed to step 7.
- `edit X` (where X is a Story title or id): regenerate that part of the plan
  and reprint the tree.
- Anything else: stop and do not write to AzDO.

Do not proceed to dry-run without explicit affirmative confirmation.

### Step 7 - dry-run

Run the helper script in dry-run mode first. This validates the plan against
the AzDO REST surface (resolving area paths, iteration paths, work item type
ids) without creating anything.

```bash
python3 scripts/azdo-apply.py \
  --plan docs/specs/azdo-plan-$(date +%Y-%m-%d).json \
  --dry-run
```

Show the dry-run output to the user. If it reports validation errors (missing
area path, malformed JSON, unknown work item type), fix the plan and rerun
dry-run; do not skip ahead.

### Step 8 - apply

After dry-run is clean, ask the user one more time, explicitly:

> Dry-run is clean. Proceed to create work items in Azure DevOps? (yes/no)

Only on a literal `yes` (case-insensitive, trimmed), proceed:

```bash
python3 scripts/azdo-apply.py \
  --plan docs/specs/azdo-plan-$(date +%Y-%m-%d).json \
  --apply \
  --org "$AZDO_ORG_URL" \
  --project "$AZDO_PROJECT" \
  --pat-env AZDO_PAT
```

If the user named a different env var than `AZDO_PAT`, pass that to
`--pat-env` and remind them to export it (`export AZDO_PAT=...`). Never echo
the PAT itself. If the user chose `az` CLI auth, omit `--pat-env` and pass
`--auth az` (per the helper script's flags).

The script writes a result log to
`docs/specs/azdo-result-<yyyy-mm-dd>.json` containing the created work item
ids per node. Summarize counts to the user:

```text
Created:
  3 Epics
  6 Features
  18 User Stories
  41 Tasks
  4 Iterations
Result log: docs/specs/azdo-result-2026-06-15.json
```

## Output checklist

- `docs/specs/azdo-plan-<yyyy-mm-dd>.json` exists and is valid JSON.
- Every Story has `acceptance_criteria` (>= 1), `story_points` in
  `{1, 2, 3, 5, 8}`, and an assigned `iteration`.
- Every Story belongs to exactly one Feature; every Feature to exactly one
  Epic. No orphaned nodes.
- Every per-sprint point sum is within `0.8x` to `1.2x` of velocity, or the
  user has explicitly approved an out-of-band sprint.
- Every FR-### from the TSD's `linked_frs` appears in at least one Story
  description.
- On `--apply` success, `docs/specs/azdo-result-<yyyy-mm-dd>.json` exists and
  the printed summary matches the plan's node counts.

## Safety

- **Default to dry-run.** Never run `--apply` as the first AzDO call.
- **Never call `--apply` without an explicit second user confirmation.** The
  first confirmation approves the plan; the second approves the side effect.
- **Never write the PAT to the plan JSON, the result JSON, the chat log, or
  any file.** Only reference the env var name.
- **On any HTTP failure mid-run**, stop. Do not retry blindly. The result JSON
  written by the script up to that point is the rollback log: it lists the
  ids that were created and can be replayed in reverse to delete them. Tell
  the user the failure point and surface the result log path.
- If the org or project does not exist, fail fast; do not attempt to create
  them.

## Examples

Sketched 4-sprint plan for the loyalty TSD (velocity 25):

```text
Sprint 1 (22 pts) - schema and earn foundation
  Story: Create loyalty_accounts and loyalty_ledger tables (3)
  Story: Add loyalty_tiers seed data (2)
  Story: Wire orderCompleted event subscription (5)
  Story: Credit ledger on completed order (5)
  Story: Reverse ledger on refund (5)
  Story: Author /loyalty/account read endpoint (2)

Sprint 2 (27 pts) - redemption API and pricing integration
  Story: POST /loyalty/redemptions handler (5)
  Story: DELETE /loyalty/redemptions/:cartId (3)
  Story: Apply redemption discount in pricing engine (5)
  Story: Emit loyalty.points.redeemed event (3)
  Story: Idempotency keys for redemption writes (3)
  Story: Rate limit redemption endpoint (3)
  Story: Cache layer for /loyalty/account (5)

Sprint 3 (24 pts) - UI and CS tooling
  Story: Account page balance and tier widget (5)
  Story: Checkout redemption flow UI (8)
  Story: CS adjustment endpoint and tool (5)
  Story: GDPR export for loyalty data (3)
  Story: GDPR delete for loyalty data (3)

Sprint 4 (21 pts) - rollout and hardening
  Story: Feature flag wiring and kill switch (3)
  Story: Staged rollout cohort plumbing (5)
  Story: e2e test - earn and redeem (5)
  Story: Observability dashboards (5)
  Story: Runbook for on-call (3)
```

## Failure modes

- **`azdo-apply.py` reports an unknown area or iteration path**: the path
  must already exist in AzDO, or the script must have permission to create
  it. Ask the user to confirm whether to create missing iterations; never
  create missing area paths automatically.
- **PAT lacks scope**: the script will return 401 or 403. Tell the user the
  required scopes (`vso.work_write`, `vso.project`) and stop.
- **Plan exceeds `sprint_count`**: do not silently extend; tell the user how
  many extra sprints are needed and ask whether to expand or trim scope.
- **A Story has no parent Feature**: reject the plan; the script will refuse
  it anyway.
- **Mid-run HTTP failure**: stop, point at the result log, do not retry the
  whole run. The user can replay only the failed branch by editing the plan
  to remove already-created subtrees.

Never apply silently. The user is the gate, twice.
