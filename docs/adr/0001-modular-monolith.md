# ADR 0001: Stay on a Modular Monolith

- Status: Accepted
- Date: 2025-01-15
- Deciders: Platform engineering team
- Supersedes: n/a

## Context

The platform has grown to roughly a dozen feature modules inside a single Express API (`apps/api`). With the loyalty and rewards feature about to be added, the team revisited whether new significant features should be built as independent microservices or remain inside the existing monolith.

The platform is operated by one product engineering team of fewer than ten engineers. Deploys are coordinated, traffic is moderate, and most cross-feature changes today still touch shared types in `packages/shared` and the checkout pipeline.

## Decision

We will continue to build the system as a modular monolith. New features, including loyalty, will be added as new modules under `apps/api/src/modules/<feature>`, with shared contracts in `packages/shared` and storefront surfaces in `apps/web`. Loyalty specifically lands as `apps/api/src/modules/loyalty`.

Modules MUST:

- Expose only their public service interface to other modules; never import another module's internal files directly.
- Own their database tables under a dedicated Postgres schema.
- Publish domain events through the shared `eventBus` rather than calling other modules' handlers directly.

Modules MUST NOT:

- Share Postgres tables across module boundaries.
- Reach into another module's internal folder structure.

## Rationale

- Team size and cognitive load: a single deployable unit is well within the operational capacity of the current team. Splitting into services would add infrastructure, on-call surface area, and cross-service contract management that we do not have headcount to absorb.
- Transactional integrity: checkout, orders, and (soon) loyalty accrual share strong consistency requirements. Keeping them in one process and one Postgres instance lets us keep these flows transactional without a saga framework.
- Refactor cost: the modular boundaries are already enforced in code review. We get most of the architectural benefits of services (clear ownership, replaceable internals) without the runtime cost.
- Observability maturity: we already have pino, Application Insights, and Log Analytics tuned for the monolith. Distributed tracing across many services would require more investment than the current pain justifies.

## Consequences

- Loyalty will ship faster because it can reuse the existing auth, persistence, and eventing infrastructure.
- The API process remains a single point of failure; we accept this and mitigate with App Service auto-heal and health probes.
- We commit to keeping module boundaries clean so that a future split (most likely starting with checkout or loyalty) remains feasible. Any PR that violates the boundary rules above will be rejected.
- The planned move from in-process `EventEmitter` to Azure Service Bus is still on the roadmap and is independent of this decision; it strengthens the option to extract a module later.

## Revisit

Re-evaluate when any of the following becomes true: the API repository has more than two teams committing to it weekly, deploy frequency is throttled by unrelated module risk, or a single module's scaling profile (CPU, memory, or DB load) materially diverges from the rest.
