---
name: transcript-to-fsd
description: Translate a meeting transcript (markdown) into a Functional Specification Document (.docx) following the canonical FSD template in docs/conventions/fsd-template.md. Triggers - "write an FSD from this transcript", "turn the meeting notes into an FSD", "FSD from transcript", "functional spec from meeting", "create the FSD".
location: project
inputs:
  - transcript_path: path to a .md transcript under docs/meetings/
  - feature_slug: short kebab-case slug (e.g., loyalty-rewards)
outputs:
  - FSD .docx under docs/specs/FSD-<slug>-<yyyy-mm-dd>.docx
---

## When to use

Invoke this skill whenever the user wants to convert a raw meeting transcript
into a structured Functional Specification Document. Recognize the following
trigger phrases:

1. "write an FSD from this transcript"
2. "turn the meeting notes into an FSD"
3. "FSD from transcript"
4. "functional spec from meeting"
5. "create the FSD"

The output is always a .docx file under `docs/specs/`, named
`FSD-<feature_slug>-<yyyy-mm-dd>.docx`. The skill is the canonical entry point
for stage 1 of the spec chain (transcript -> FSD -> TSD -> AzDO).

## When NOT to use

- If the transcript file is missing or unreadable, do not fabricate content.
  Ask the user for the correct path via `ask_user`.
- If the user explicitly wants a markdown FSD rather than a .docx, redirect:
  explain that this repo standardizes on .docx FSDs (the helper script enforces
  the structure) and offer to produce the .docx, then optionally export a .md
  preview from it.
- If the transcript is clearly off-topic (e.g., a recorded standup with no
  product discussion), stop and confirm with the user before proceeding.
- If the user wants a TSD or AzDO breakdown, hand off to `fsd-to-tsd` or
  `tsd-to-azdo` instead.

## Required inputs and prompts

The skill needs two inputs. If either is missing, prompt the user with
`ask_user` before doing any work.

- `transcript_path`: path to a markdown transcript under `docs/meetings/`.
  Example: `docs/meetings/2026-06-10-loyalty-kickoff-transcript.md`.
- `feature_slug`: short kebab-case identifier used in the output filename and
  inside the FSD as the canonical feature reference. Example: `loyalty-rewards`.

If the user gave a slug only (no transcript), look in `docs/meetings/` for the
most recent file whose name contains that slug and confirm with the user before
proceeding. If multiple match, list them and ask which one.

Compute the date stamp as `date +%Y-%m-%d` in the host timezone unless the user
specifies a different date.

## Context the skill must read first

Read these files in full before extracting anything from the transcript. Do not
skim. Do not summarize before extraction; the FSD structure depends on lossless
capture.

1. `docs/conventions/fsd-template.md`. This is the canonical structure for the
   FSD. The numbered sections in the template map 1:1 to the JSON spec the
   helper script consumes. Do not invent sections, rename headings, or reorder
   them.
2. `docs/architecture.md`. This grounds technical scope and dependency notes in
   the actual platform. Use it to flag which components an FR likely touches
   (note: capture the hint, but the detailed mapping is the TSD's job, not the
   FSD's).
3. The transcript itself. Read it end-to-end before tagging anything. Many
   functional requirements are stated as casual asides; you will miss them if
   you only read once.

## Extraction procedure

The procedure is five passes. Do not skip passes; the helper script's
validator depends on the discipline.

### Pass 1 - line tagging

Walk the transcript top to bottom. For every utterance (or paragraph in a
narrated transcript), assign zero or more of these tags. Keep the speaker name
and the timestamp marker (e.g., `[00:14:32]`) attached to every tagged line.

- `GOAL` - business outcome the team wants.
- `FR` - functional requirement (something the system must do).
- `NFR` - non-functional requirement (performance, availability, security,
  privacy, accessibility, observability).
- `ASSUMPTION` - stated assumption that affects scope.
- `OPEN_QUESTION` - explicit unanswered question; capture verbatim.
- `RISK` - risk or concern raised by anyone.
- `ACTION` - action item with an owner.
- `OUT_OF_SCOPE` - explicitly excluded items; record the speaker and reason.
- `DECISION` - a decision the group landed on.

### Pass 2 - clustering and stable IDs

Cluster the tagged lines into deduplicated entries. Assign stable IDs:

- User stories: `US-001`, `US-002`, ...
- Functional requirements: `FR-001`, `FR-002`, ...
- Non-functional requirements: `NFR-001`, `NFR-002`, ...
- Open questions: `OQ-001`, `OQ-002`, ...
- Risks: `R-001`, `R-002`, ...

IDs are stable: once assigned in this run, they never change. If two lines
describe the same FR, merge them into one FR and keep both source quotes.

### Pass 3 - JSON spec construction

Build the JSON object that `scripts/generate-fsd.py` consumes. Read the
docstring at the top of `scripts/generate-fsd.py` for the authoritative schema.
The shape looks roughly like this:

```json
{
  "feature_slug": "loyalty-rewards",
  "title": "Loyalty and Rewards",
  "status": "Draft",
  "version": "0.1.0",
  "authors": ["..."],
  "stakeholders": [{"name": "...", "role": "..."}],
  "goals": ["..."],
  "non_goals": ["..."],
  "in_scope": ["..."],
  "out_of_scope": ["..."],
  "user_stories": [
    {"id": "US-001", "persona": "Shopper", "story": "As a shopper I want ...",
     "acceptance_criteria": ["..."]}
  ],
  "functional_requirements": [
    {"id": "FR-001", "title": "...", "description": "...", "priority": "Must"}
  ],
  "non_functional_requirements": [
    {"id": "NFR-001", "category": "Performance", "description": "..."}
  ],
  "assumptions": ["..."],
  "open_questions": [
    {"id": "OQ-001", "question": "...", "owner": "..."}
  ],
  "risks": [
    {"id": "R-001", "description": "...", "mitigation": "..."}
  ],
  "dependencies": ["..."],
  "traceability": [
    {"fr_id": "FR-001", "source_quote": "...", "speaker": "Priya",
     "timestamp": "00:14:32"}
  ]
}
```

### Pass 4 - traceability

Every FR-### in `functional_requirements` MUST appear in `traceability` with:

- the verbatim source quote (one or two sentences from the transcript),
- the speaker name as it appears in the transcript,
- the timestamp marker.

If a quote spans multiple speakers, pick the speaker who articulated the
requirement most clearly and reference the exchange in the quote field. The
helper script will refuse to write the .docx if any FR is missing from the
traceability list. Do not retry blindly on a validation error; reread the
transcript and add the missing source.

### Pass 5 - generate the .docx

Pipe the JSON into the helper script:

```bash
JSON=$(cat <<'EOF'
{ ... }
EOF
)
python3 scripts/generate-fsd.py \
  --input - \
  --output "docs/specs/FSD-${SLUG}-$(date +%Y-%m-%d).docx" <<< "$JSON"
```

If shell heredoc quoting is awkward, write the JSON to a scratch file in the
working directory (not `/tmp`) and pass it via stdin redirection:

```bash
python3 scripts/generate-fsd.py \
  --input - \
  --output "docs/specs/FSD-loyalty-rewards-2026-06-10.docx" \
  < ./.fsd-spec.json
rm ./.fsd-spec.json
```

Report the absolute path of the generated file on success.

## Output checklist

Before declaring success, verify:

- The output file exists at `docs/specs/FSD-<slug>-<yyyy-mm-dd>.docx`.
- Every FR id from section 7 (Functional Requirements) appears in section 14
  (Traceability). The script enforces this; if it passes, you are good.
- `status` is set. Default to `Draft` unless the transcript records a decision
  to publish.
- At least one stakeholder is named.
- `in_scope` has at least one entry.
- `open_questions` has at least one entry, even if it is "None recorded" with a
  named owner; an FSD with zero open questions usually means the extraction
  missed something.

## Examples

Worked example using `docs/meetings/2026-06-10-loyalty-kickoff-transcript.md`.
Abbreviated extracted entries:

```json
{
  "user_stories": [
    {"id": "US-001", "persona": "Shopper",
     "story": "As a shopper I want to earn points on every purchase so that I am rewarded for repeat business.",
     "acceptance_criteria": [
       "Points accrue at checkout completion, not at order placement.",
       "Refunds reverse the corresponding points within 24 hours."
     ]}
  ],
  "functional_requirements": [
    {"id": "FR-001", "title": "Points accrual on completed orders",
     "description": "The system shall credit loyalty points to the shopper account when an order transitions to status=completed.",
     "priority": "Must"},
    {"id": "FR-002", "title": "Points redemption at checkout",
     "description": "Shoppers shall be able to redeem points for a cart-level discount in increments of 100 points = 1 USD.",
     "priority": "Must"},
    {"id": "FR-003", "title": "Tier progression",
     "description": "Shoppers shall progress through Silver/Gold/Platinum tiers based on rolling 12-month spend.",
     "priority": "Should"}
  ],
  "non_functional_requirements": [
    {"id": "NFR-001", "category": "Performance",
     "description": "Points balance read p95 < 150 ms at the account page."}
  ],
  "traceability": [
    {"fr_id": "FR-001",
     "source_quote": "We only credit points once the order is actually completed, not at placement, otherwise refunds get messy.",
     "speaker": "Priya", "timestamp": "00:09:14"},
    {"fr_id": "FR-002",
     "source_quote": "Hundred points equals a dollar off, applied at the cart level.",
     "speaker": "Marco", "timestamp": "00:21:48"},
    {"fr_id": "FR-003",
     "source_quote": "Tiers are Silver, Gold, Platinum, and they reset on a rolling twelve month window.",
     "speaker": "Aisha", "timestamp": "00:34:02"}
  ]
}
```

The resulting file would be `docs/specs/FSD-loyalty-rewards-2026-06-10.docx`.

## Failure modes

- **Validation error from `generate-fsd.py`** (e.g., "FR-004 missing from
  traceability"): the JSON is wrong. Do not retry the script. Open the
  transcript, locate the missing source, add the entry, and rerun once.
- **Script reports duplicate IDs**: clustering in pass 2 is broken. Recompute
  IDs from scratch; do not patch in place.
- **`python-docx` import error**: tell the user to run
  `pip install python-docx` once. Do not vendor the dependency.
- **Output path collision**: if a file already exists at the target path, do
  not overwrite. Bump the version field and append `-v2` to the filename, then
  ask the user whether to keep both or replace.
- **Transcript has no clear FRs**: stop. Tell the user the transcript looks
  more like a status update than a kickoff and ask whether to proceed with a
  best-effort draft or abort.

Never invent FRs that are not supported by a transcript quote. The traceability
table is the contract.
