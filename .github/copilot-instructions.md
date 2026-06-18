# Copilot instructions for Contoso Commerce

This file gives GitHub Copilot (CLI and IDE) the repo-level context it needs
to make safe, idiomatic changes to this codebase. Read this before any other
guidance.

## Repository shape

Contoso Commerce is a brownfield monorepo using **npm workspaces**:

- `apps/api` - Node.js 20 + TypeScript Fastify API. Entry points live under
  `apps/api/src`. Database access uses raw SQL against Postgres 15; the
  schema is in `apps/api/src/db/schema.sql`.
- `apps/web` - React 18 + TypeScript storefront built with Vite.
- `packages/*` - shared TS libraries consumed by both apps.

All TypeScript is **ESM**. Do not introduce CommonJS modules. Target is
declared centrally in `tsconfig.base.json`.

## Conventions

- **Indentation**: 2 spaces. Enforced by `.editorconfig` and Prettier.
- **Validation**: use **zod** for any runtime input boundary (HTTP handlers,
  event consumers, config loaders). Do not hand-roll type guards.
- **Logging**: use **pino** with structured fields. Do not log secrets or
  raw PII. Use the existing logger instance from `apps/api/src/log.ts`
  rather than constructing new ones.
- **Database migrations**: **additive only**. Allowed: `ALTER TABLE ... ADD
  COLUMN`, `CREATE TABLE`, `CREATE INDEX`, `CREATE TYPE`. Forbidden in
  feature branches: `DROP`, destructive `ALTER`, column renames, type
  narrowing. Destructive changes go through a separate spec and a dedicated
  multi-phase rollout.
- **API contracts**: every endpoint has explicit request and response zod
  schemas, an idempotency strategy where relevant, and documented error
  codes.
- **Eventing**: use the bus in `apps/api/src/events/bus.ts`. Event names are
  dotted lower-case (e.g., `loyalty.points.credited`). Schemas live next to
  the publisher.
- **Tests**: Vitest for unit and integration; Playwright for e2e. New
  features add at least one of each tier.

## Spec-driven development

When a user asks for any of the following, prefer the dedicated skills under
`.github/skills/` over ad-hoc generation:

- A **Functional Specification Document** from a meeting transcript:
  `.github/skills/transcript-to-fsd/SKILL.md`.
- A **Technical Specification Document** from an FSD:
  `.github/skills/fsd-to-tsd/SKILL.md`.
- An **Azure DevOps work item plan** from a TSD:
  `.github/skills/tsd-to-azdo/SKILL.md`.

All specs live under `docs/specs/` and follow the templates in
`docs/conventions/` (`fsd-template.md`, `tsd-template.md`). The architecture
of record is `docs/architecture.md`; consult it before proposing technical
changes.

Do not hand-edit generated `.docx` specs. If a spec is wrong, fix the JSON
input and re-run the skill.

## Writing style (code, comments, commits, docs)

- **No emojis** anywhere: not in code, comments, commit messages, PR
  descriptions, generated docs, or chat replies.
- **No em dashes (` - ` rendered as the long dash) or en dashes**. Use
  commas, colons, parentheses, or the word "to" for ranges. A normal hyphen
  is fine in compound words (`follow-up`, `well-known`).
- Prefer plain, declarative sentences. Avoid marketing language in technical
  docs.

## Git and branches

- Branch naming: `<author-github>/<short-slug>`, e.g.,
  `sabajamalian/loyalty-ledger-index`.
- Commits: imperative mood, conventional prefix optional but encouraged
  (`feat:`, `fix:`, `chore:`, `docs:`).
- Do not rewrite history on shared branches. Force-pushes are allowed only
  on personal branches before review.

## Safety rails

- Do not commit secrets. PATs, API keys, and database URLs come from env
  vars; reference variable names, never values.
- Do not call external services from build scripts.
- The AzDO applier defaults to `--dry-run`. Never invoke `--apply` without
  an explicit, second user confirmation captured in the session.
