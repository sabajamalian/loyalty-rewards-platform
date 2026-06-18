# Architecture

## Overview

This document describes the current architecture of the e-commerce platform and the context in which the new loyalty and rewards feature will be built. The platform is a brownfield Node.js and TypeScript monorepo serving a direct-to-consumer storefront, operated by a single product engineering team and deployed to Microsoft Azure. Loyalty will be added as a new module inside the existing modular monolith, not as a separate service.

## Current System Architecture

The repository is a pnpm-based monorepo with three top-level workspaces:

- `apps/api`: the Express + TypeScript HTTP API. It owns all business logic, persistence, and outbound integrations. It is structured into feature modules (catalog, cart, checkout, orders, users, payments) under `apps/api/src/modules`.
- `apps/web`: the customer-facing storefront, built with React 18, Vite, and TypeScript. It consumes the API over HTTPS and is rendered as a SPA.
- `packages/shared`: shared TypeScript types, Zod validation schemas, and small pure utilities reused by both `apps/api` and `apps/web`. DTOs for API requests and responses live here so that the contract is enforced on both sides.

The loyalty feature will land as a new module at `apps/api/src/modules/loyalty`, with corresponding shared types in `packages/shared/src/loyalty` and storefront views under `apps/web/src/features/loyalty`.

## Data Stores

Postgres is the system of record. The current logical schemas are:

- `commerce`: products, variants, inventory, prices, promotions.
- `identity`: users, addresses, consents, refresh tokens.
- `orders`: carts, orders, order_items, payments, refunds.
- `audit`: append-only audit log for sensitive mutations.

A new `loyalty` schema is planned for the new feature (accounts, ledger entries, tier definitions, redemptions).

Redis is used for two responsibilities only:

1. Short-lived caching of read-heavy product and pricing data (TTL 30 to 120 seconds).
2. Rate limiting for public API endpoints, using a fixed-window counter keyed by client IP and route.

Redis is never used as a primary store. Anything that must survive a cache flush lives in Postgres.

## Authentication and Sessions

The API uses stateless JWT access tokens (15 minute TTL) signed with RS256, paired with opaque refresh tokens stored in Postgres (`identity.refresh_tokens`) with rotation on use. Access tokens carry `sub`, `roles`, and `sid`. The web app stores the access token in memory and the refresh token in an HttpOnly, Secure, SameSite=Lax cookie. Logout revokes the refresh token row. There is no server-side session store beyond refresh tokens.

## Pricing and Checkout Pipeline

Checkout is a deterministic pipeline executed on the API. Each step receives the cart context and returns an updated, immutable snapshot:

1. Validate cart (stock, availability, customer eligibility).
2. Price items (list price, promotions, line-item discounts).
3. Apply tax (region-based, via the tax service adapter).
4. Apply shipping (rate selection, carrier quote).
5. Authorize payment (payment provider adapter).
6. Persist order (transactional write across `orders` tables).
7. Emit events (see Eventing).

Loyalty discounts will be introduced as a new step between step 2 and step 3 ("apply loyalty"), so that taxes are computed on the post-loyalty subtotal. This ordering is deliberate and any loyalty design must respect it.

## Eventing

Today the API uses a single in-process Node `EventEmitter` exposed as `eventBus`. Handlers are registered at boot. Existing events:

- `order.placed`
- `order.fulfilled`
- `user.created`

The team has agreed to migrate to Azure Service Bus topics in a follow-up initiative. New code SHOULD be written so that the publish call site does not assume in-process delivery (no synchronous return values, no shared memory between publisher and handler). Loyalty will publish at least `loyalty.points.accrued` and `loyalty.points.redeemed`.

## Deployment and Environments

Three environments: `dev`, `staging`, `prod`. Each is a separate Azure resource group with isolated data.

- API: Azure App Service (Linux, Node 20 LTS), one plan per environment.
- Web: Azure Static Web Apps, with the API wired as a linked backend.
- Database: Azure Database for PostgreSQL Flexible Server.
- Cache: Azure Cache for Redis (Standard tier in staging and prod).
- CI/CD: GitHub Actions. Pull requests run lint, type-check, unit, and integration tests. Merges to `main` deploy to dev automatically; staging and prod are gated by manual approval.

## Observability

Structured logging uses pino with a request-scoped child logger and correlation ID. Logs ship to an Azure Log Analytics workspace. Application Insights provides distributed tracing, dependency telemetry, and availability tests for both the API and the web app. Custom metrics are emitted via the Application Insights SDK. All loyalty endpoints MUST emit the standard request log fields plus a `loyaltyAccountId` when known.

## Known Constraints and Tech Debt

- The API is a monolithic deploy unit. Modules are well-separated in code, but they are not separately deployable, so a regression in one can block releases for all.
- There is no feature flag system. Rollout is currently done by deploy or environment variable, which is coarse and not user-targeted. Loyalty rollout will need a lightweight flag layer before launch.
- Database migrations are managed manually via `node-pg-migrate`. They are reviewed in PRs and applied by the deploy job, but there is no automated drift detection between environments.
- GDPR data export is partly manual: deletion is automated, but export still requires an engineer to run a script and mail the artifact.
- Eventing layer test coverage is thin and will need to be raised before the Service Bus migration.

## Glossary

- API: the Express service in `apps/api`.
- Web: the storefront in `apps/web`.
- Module: a feature folder under `apps/api/src/modules` with its own routes, services, and persistence.
- Loyalty account: a user's enrollment record in the loyalty program.
- Points ledger: append-only record of point accruals and redemptions.
- Tier: a status level (e.g., Silver, Gold) computed from rolling activity.
