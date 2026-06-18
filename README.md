# Contoso Commerce Platform

[![CI](https://img.shields.io/badge/CI-pending-lightgrey.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](#license)
[![Node](https://img.shields.io/badge/node-20.x-brightgreen.svg)](#)

Contoso Commerce is the e-commerce platform powering Contoso's storefronts. It
is a Node.js (API) + React (web) monorepo using npm workspaces, TypeScript end
to end, and Postgres for persistence. The repo is brownfield: most of the
checkout, pricing, and account flows already exist; new initiatives (like the
upcoming Loyalty and Rewards work) are layered onto the existing services
through additive schema changes and feature flags.

## Tech stack

| Layer            | Technology                                              |
|------------------|---------------------------------------------------------|
| API              | Node.js 20, TypeScript, Fastify, zod, pino              |
| Web              | React 18, TypeScript, Vite                              |
| Database         | Postgres 15, additive migrations (no destructive DDL)   |
| Eventing         | Internal event bus (`apps/api/src/events/bus.ts`)       |
| Tests            | Vitest (unit + integration), Playwright (e2e)           |
| Lint and format  | ESLint, Prettier (2-space indent)                       |
| Package manager  | npm 10, npm workspaces                                  |
| CI               | GitHub Actions                                          |

## Local development

One-time setup:

```bash
nvm use            # respects .nvmrc (Node 20)
npm install        # installs all workspaces
pip install python-docx requests   # used by the spec helper scripts
```

Run the stack locally:

```bash
npm run dev        # starts api on :8080 and web on :5173
npm run test       # full test suite across workspaces
npm run lint       # eslint + prettier check
```

The API expects a Postgres URL in `DATABASE_URL`. See `apps/api/README.md`
for migration commands.

## Repo layout

```
.
├── apps/
│   ├── api/                # Fastify API (TypeScript)
│   │   └── src/
│   │       ├── db/schema.sql
│   │       ├── events/bus.ts
│   │       ├── routes/checkout.ts
│   │       └── services/pricing.ts
│   └── web/                # React storefront
│       └── src/pages/
│           ├── Account.tsx
│           └── Checkout.tsx
├── packages/               # shared TS libraries
├── docs/
│   ├── architecture.md     # current architecture (source of truth)
│   ├── conventions/        # FSD/TSD templates
│   ├── meetings/           # raw meeting transcripts
│   └── specs/              # generated FSD/TSD .docx files + AzDO plans
├── scripts/
│   ├── generate-fsd.py     # JSON spec -> FSD .docx
│   ├── generate-tsd.py     # JSON spec -> TSD .docx
│   └── azdo-apply.py       # plan JSON -> Azure DevOps work items
└── .github/
    ├── copilot-instructions.md
    └── skills/
        ├── transcript-to-fsd/SKILL.md
        ├── fsd-to-tsd/SKILL.md
        └── tsd-to-azdo/SKILL.md
```

## Spec-driven development with Copilot CLI

This repo uses GitHub Copilot CLI skills to drive a deterministic, traceable
path from a meeting transcript to scheduled Azure DevOps work items. The
chain is:

```
docs/meetings/*.md
   |  [skill 1] transcript-to-fsd
   v
docs/specs/FSD-<slug>-<date>.docx
   |  [skill 2] fsd-to-tsd
   v
docs/specs/TSD-<slug>-<date>.docx
   |  [skill 3] tsd-to-azdo
   v
Azure DevOps Epics, Features, Stories, Tasks, Iterations
```

The three skills live under `.github/skills/`:

- `.github/skills/transcript-to-fsd/SKILL.md` - turns a meeting transcript
  into a Functional Specification Document. Validates that every functional
  requirement is traceable back to a transcript quote with speaker and
  timestamp.
- `.github/skills/fsd-to-tsd/SKILL.md` - turns an FSD into a Technical
  Specification Document grounded in `docs/architecture.md` and the actual
  codebase. Enforces additive-only Postgres DDL, requires Mermaid diagrams,
  and links every FR to a TSD section.
- `.github/skills/tsd-to-azdo/SKILL.md` - decomposes a TSD into a four-level
  AzDO work item tree (Epic > Feature > Story > Task), distributes Stories
  into sprints by velocity, and applies the plan via a confirmation-gated
  dry-run/apply flow.

### One-time setup for the skills

```bash
pip install python-docx requests
```

The first dependency is used by the doc generators; the second by the AzDO
applier.

### How to invoke them

In Copilot CLI, ask in natural language. Each skill recognizes a handful of
trigger phrases listed in its SKILL.md frontmatter. Examples:

- "Write an FSD from `docs/meetings/2026-06-10-loyalty-kickoff-transcript.md`."
- "Now write a TSD from that FSD."
- "Create the AzDO work items from the TSD."

The skills will prompt for any inputs they need (feature slug, AzDO org URL,
project, area path, sprint cadence, velocity, auth env var). Runtime AzDO
parameters are never hardcoded in the repo.

### Generated artifacts

All generated specs land in `docs/specs/`:

- `FSD-<slug>-<yyyy-mm-dd>.docx`
- `TSD-<slug>-<yyyy-mm-dd>.docx`
- `azdo-plan-<yyyy-mm-dd>.json`
- `azdo-result-<yyyy-mm-dd>.json` (only on successful `--apply`)

## Loyalty and Rewards (upcoming)

The next major initiative is Loyalty and Rewards: points accrual on completed
orders, cart-level redemption at checkout, and tier progression
(Silver/Gold/Platinum) on rolling 12-month spend. The kickoff transcript is
at:

```
docs/meetings/2026-06-10-loyalty-kickoff-transcript.md
```

To bootstrap the spec chain for it:

```text
"Write an FSD from docs/meetings/2026-06-10-loyalty-kickoff-transcript.md
 with feature_slug loyalty-rewards."
```

then follow up with the TSD and AzDO skills. The resulting plan will land in
`docs/specs/`.

## Contributing

- Branch naming: `<author-github>/<short-slug>`, e.g.,
  `sabajamalian/loyalty-ledger-index`.
- Commits: conventional, imperative mood. No emoji, no em dashes anywhere.
- Code style: 2-space indent, ESM, zod for runtime validation, pino for
  logging, additive SQL migrations only.
- Open a PR against `main`. CI must be green; at least one reviewer required.
- Specs: do not hand-edit generated `.docx` files. Re-run the relevant skill
  with an updated JSON instead.

## License

MIT. See [LICENSE](LICENSE) for full text.
