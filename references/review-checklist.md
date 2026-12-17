# Review checklist

Use this as an evaluation index, not a second policy copy. Read every applicable linked section in full and assess its conditions/exceptions; a checkbox or clean deterministic run is not semantic proof. Classify proven M/active-D violations as errors, non-binding D departures as warnings, and semantic uncertainty as manual review.

## Project policy

Read [configuration.md](configuration.md): policy levels, complete schema/defaults, O dependencies, coverage registry, safe discovery, drift, and mature/monorepo rules.

- Is execution independent from state access? Verify the effective pair, including contractual versus private storage, reset, and public prerequisites, across every selected protocol.
- Is the governing policy/temporary boundary explicit and are active choices respected?
- Were mandatory surfaces distinguished from valid SSR/non-contract exclusions and actual conflicts surfaced?
- Were consent, install destination, invalid-policy handling, and legacy-scope boundaries preserved?

## Contract boundary and coverage

Read [Scope and invocation](contracts.md#scope-and-invocation), [Operation coverage and layout](contracts.md#operation-coverage-and-layout), and the [reconciliation applicability path](reconciliation.md#applicability-and-structural-preservation).

For full semantic work, apply the entire scoped protocol: requirements-first catalog; authority; scope gate; exact five statuses; both traceability directions; layout roles; scenario dimensions; complete promises; independent encoding; source counterfactuals; contract drift; completion report. Do not equate directory/primary-node presence with scenario evidence. For structural-only work, evaluate preservation and touched roles without an unrelated authority/coverage census; report discovered old issues separately.

When triggered, read [Idempotency](contracts.md#idempotency-contracts), [WebSocket](contracts.md#websocket-contracts), and [Migrations and database transactions](infrastructure.md#migrations-and-database-transactions). Check their repetition/current-protocol/legacy-format limits, not invented optional variants. Scheduler registration, handler/runtime separation, settlement evidence, topology exclusion, and flat opt-in health checks are specified in Operation coverage and layout.

## Cases and assertions

Read [Test shape and assertions](contracts.md#test-shape-and-assertions), [Naming and layering](contracts.md#naming-and-layering), [Parametrization](contracts.md#parametrization), [Errors and matchers](contracts.md#errors-and-matchers), and [Failure signaling](contracts.md#failure-signaling).

- Does each node prove one complete case through truthful final names and visible arrange/invocation/assertions?
- Are primary/variation layering, natural exact/partial/projection semantics, multiplicity, TestClass isolation, parameter freshness/IDs, pure response builders, and original traceback behavior preserved under their precise canonical conditions?

## Validation and performance doubles

Read the full [Validation](contracts.md#validation) and [Performance doubles](contracts.md#performance-doubles) sections when applicable. Assess homogeneous acceptance/rejection matrices, enum/non-enum boundaries, rejection safety, and the complete double/probe conditions. A runtime probe is not a performance double or handler-domain proof.

## Fixtures and composition

Read [fixtures.md](fixtures.md) in full for touched/reviewed support: ownership/import and value direction; owner-relative API names; conftest/privacy; purposeful capabilities; configuration isolation; public application/client/worker composition; reuse/typed contexts; one native async runtime; effective resource lifecycle.

Trace actual reachable capabilities and called factories, not annotations, class names, or fixture decorators alone. Read [Broker topology bootstrap](infrastructure.md#broker-topology-bootstrap) for messaging fixtures and verify the private real-bootstrap lifecycle, not a copied topology oracle.

## Repositories and generated data

Read [repositories.md](repositories.md) in full when state/builders/matchers/time are involved. Assess owned minimal CRUD/cardinality/bulk/aggregate capabilities; Core rollback or committed-concurrency adapters; natural vs typed results; known-handle reuse; facade/seed/replay; file builders; pure matcher semantics; and real clock/TTL evidence. Response-oracle purity/names remain canonical in [Expected response builders](contracts.md#expected-response-builders).

## Infrastructure, messaging, and time

Read [infrastructure.md](infrastructure.md) in full for provisioning, migrations/transactions/savepoints, messaging, Services, retry/timeout, or completion changes. Trace selected provider, isolated ownership/cleanup, migration-data exclusion, bootstrap-only topology, test-owned wire artifacts, exact-cardinality adapters, and genuinely deterministic no-wait messaging. Inspect library defaults; non-messaging minimum-timeout/immediate-poll exceptions do not loosen messaging's ban. Time evidence additionally follows [Time-dependent artifacts](repositories.md#time-dependent-artifacts).

## Audit result

Apply [finding resolution](resolution.md) before reporting. Distinguish
verified corrections, prior decisions still valid, unresolved choices and
coverage gaps from raw diagnostics and manual tasks.

Read [tooling.md](tooling.md) in full for checker modes/scopes, deterministic ownership, all independent `SEM*` owners, and limitations.

- Are complete owning components and required shared-support paths selected without expanding focused work into a whole-suite audit?
- Were all applicable semantic items resolved with concrete evidence, warnings/manual items evaluated, and optional delegation kept under primary census/policy ownership?
- Does the [completion report](reconciliation.md#completion-report) (or limited structural-preservation report) state boundary, exclusions, commands/counts, changes, pre-existing M violations, and blockers without overstating conformance?
