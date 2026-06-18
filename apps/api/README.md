# @loyalty/api

Storefront API for the loyalty-rewards-platform monorepo.

Node 20 service built on Express with Postgres (via `pg`) for persistence,
Redis (via `ioredis`) for session and cart caching, JWT-based auth, and
structured logging through pino. Deployed to Azure App Service via the
pipelines defined in the sibling `infra/` repository. Local development
uses `tsx watch` and a docker-compose stack for Postgres and Redis.
