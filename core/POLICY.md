# Pytest Blackbox

Protect application-owned contracts through the real composed application, not unit tests or dependency-reliability tests. This policy and every applicable canonical section below are normative; routing limits reading to the task, not compliance to a convenient subset.

## Policy levels

- **M — mandatory invariant.** Applies in every supported project; a mechanically proven violation is an audit error.
- **D — adaptive default.** Advisory until a coherent project-wide choice is confirmed; contradiction of a recorded choice is configuration drift and an audit error. Non-binding departures are warnings.
- **O — opt-in capability.** Inactive without explicit selection.

The complete schema, defaults, permitted exceptions, and authorization boundaries live in [configuration.md](../references/configuration.md). Never configure M rules, operation trivia, or per-operation exemptions.

## Project onboarding

Inspect the nearest applicable `[tool.pytest-blackbox]` before work. For deterministic lint without policy use defaults and disclose limitations; no onboarding questions. Otherwise if absent, read [Read-only discovery](../references/configuration.md#read-only-discovery) and the [discover workflow](../skills/discover/SKILL.md). Mutating test workflows finish confirmed onboarding before test edits; read-only review/audit may use the explicitly confirmed temporary-policy path without configuration or installation writes. Discovery is a safe scan, not permission to import/start the application or contact systems. For read-only assessments, consult only the sections relevant to the temporary decisions. Read the configuration schema and managed-dependency sections before proposing persistent policy or installs; show the exact patch/command and honor O consent.

## Mandatory contract boundary

- Use a supported real public application composition/invocation boundary; no internal patching, test-only entrypoints, or production-derived inputs/oracles. Missing general composition seams are blockers requiring separate production authorization.
- Keep every test-owned protocol/outcome type a minimal projection of the current public contract.
- Cover each product HTTP/JSON-RPC/WebSocket operation, public CLI command and registered job/scheduler/incoming handler independently. Documentation-only generation and topology are not coverage surfaces. Internal operator SSR and generalized non-contract surfaces follow confirmed coverage policy, never a product-API exemption.
- Keep one complete case and normally one tested public invocation per test. Repetition requires an authoritative promise; concurrency additionally requires its active D choice. Arrange through test capabilities. [State access](../references/configuration.md#external-targets) governs public prerequisites versus repository setup.
- Assertions stay visible and independent. Preserve complete primary contracts, natural observations, multiplicity, and the narrowly defined partial/projection exceptions.
- Fixtures own lifecycle and privacy; tests receive purposeful public capabilities, not raw runtime/storage handles. For in-process targets ordinary database cases share the application's function-scoped rollback connection; enabled concurrency is the committed-state exception. External targets isolate and reset state across the process boundary.
- No sleeping, fake clocks, hidden retry/backoff, infrastructure/startup tests, migration-data tests, or collected topology tests. Messaging requires deterministic completion and genuine no-wait collection.
- Scope all changes and claims. Read-only evaluation never authorizes repair. Known legacy violations are reported, not silently blessed or broadly refactored.

These are guardrails, not substitutes for the detailed conditions and exceptions in the canonical references.

## Required reading by task

Read each triggered section in full before acting, not entire handbooks. Use their contents to select matching subsections. Conditional examples are guidance, not additional requirements; never skip an applicable invariant. Keep coherent mature layouts unless a move is authorized.

- Semantic work: choose [depth](../references/reconciliation.md#applicability-and-structural-preservation) first. For review/audit add the [checklist](../references/review-checklist.md); when evaluating findings use [resolution](../references/resolution.md). Full work includes every applicable concern below.
- New or changed behavior, including specification-only work: [test-first](../references/contracts.md#contract-first-test-first-workflow) and [business cases](../references/contracts.md#requirements-first-business-cases) before design.
- Cases: [scope](../references/contracts.md#scope-and-invocation), [shape](../references/contracts.md#test-shape-and-assertions) and [naming](../references/contracts.md#naming-and-layering). Default to module functions. Read the [TestClass exception](../references/contracts.md#testclass-exception) only when working with a pytest class or considering grouping cases with expensive shared preparation under active `prefer_test_classes`. In [contracts](../references/contracts.md#contents) add the corresponding sections for scenario design, repetition, WebSocket, doubles/probes, parametrization, validation, errors/matchers and failure signaling.
- For an isolated case in an established operation, check [categories](../references/contracts.md#case-categories) and [affected owners](../references/reconciliation.md#layout-role-pass). Read the full [layout](../references/contracts.md#operation-coverage-and-layout) for new or disputed owners, changes to hierarchy or coverage choices, and full work.
- Support: [ownership](../references/fixtures.md#ownership-and-dependency-direction) and [lifetime](../references/fixtures.md#scope-and-cleanup), plus matching sections on naming, fixture privacy, configuration, client/worker composition, reuse or async runtime.
- Storage: [boundary](../references/repositories.md#repository-boundary) and applicable interfaces, aggregates and artifact inspection. For generated data, payloads, matchers or time/TTL alone read just those sections of [repositories](../references/repositories.md#contents).
- Environment: [reliability](../references/infrastructure.md#reliability-boundary) and the affected lifecycle, migrations, storage, topology, messaging, services or timeout sections. Check [waits](../references/infrastructure.md#no-sleeping-retries-or-wall-clock-waits) for messaging and retries, including inherited defaults.
- [Configuration](../references/configuration.md#contents): match target/access, coverage choices, discovery, dependency consent, drift and monorepo boundaries to the task. [Running checks](../references/tooling.md#running-checks) covers CLI usage; consult tool-specific details only when applicable.
- [Performance](../references/performance.md) for speed, reuse and parallel setup. [Final run](../references/performance.md#final-run) for broad refactors, mass coverage or shared infrastructure changes regardless of review depth.
