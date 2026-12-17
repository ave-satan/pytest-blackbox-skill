# Pytest Blackbox

Protect application-owned contracts through the real composed application, not unit tests or dependency-reliability tests. This policy and every applicable canonical section below are normative; routing limits reading to the task, not compliance to a convenient subset.

## Policy levels

- **M — mandatory invariant.** Applies in every supported project; a mechanically proven violation is an audit error.
- **D — adaptive default.** Advisory until a coherent project-wide choice is confirmed; contradiction of a recorded choice is configuration drift and an audit error. Non-binding departures are warnings.
- **O — opt-in capability.** Inactive without explicit selection.

The complete schema, defaults, permitted exceptions, and authorization boundaries live in [configuration.md](../references/configuration.md). Never configure M rules, operation trivia, or per-operation exemptions.

## Project onboarding

Inspect the nearest applicable `[tool.pytest-blackbox]` before work. If absent, read [Read-only discovery](../references/configuration.md#read-only-discovery) and the [discover workflow](../skills/discover/SKILL.md). Mutating test workflows finish confirmed onboarding before test edits; read-only review/audit/lint may use the explicitly confirmed temporary-policy path without configuration or installation writes. Discovery is a safe scan, not permission to import/start the application or contact systems. Read configuration's schema and managed-dependency sections before proposing policy or installs; show the exact patch/command and honor O consent.

## Mandatory contract boundary

- Use a supported real public application composition/invocation boundary; no internal patching, test-only entrypoints, or production-derived inputs/oracles. Missing general composition seams are blockers requiring separate production authorization.
- Keep every test-owned protocol/outcome type a minimal projection of the current public contract.
- Cover each product HTTP/JSON-RPC/WebSocket operation and registered job/scheduler/incoming handler independently. Documentation-only generation and topology are not coverage surfaces. Internal operator SSR and generalized non-contract surfaces follow confirmed coverage policy, never a product-API exemption.
- Keep one complete case and normally one tested public invocation per test. Repetition requires an authoritative promise; concurrency additionally requires its active D choice. Arrange through test capabilities. Only [external targets](../references/configuration.md#external-targets) may need public prerequisite calls.
- Assertions stay visible and independent. Preserve complete primary contracts, natural observations, multiplicity, and the narrowly defined partial/projection exceptions.
- Fixtures own lifecycle and privacy; tests receive purposeful public capabilities, not raw runtime/storage handles. For in-process targets ordinary database cases share the application's function-scoped rollback connection; enabled concurrency is the committed-state exception. External targets isolate and reset state across the process boundary.
- No sleeping, fake clocks, hidden retry/backoff, infrastructure/startup tests, migration-data tests, or collected topology tests. Messaging requires deterministic completion and genuine no-wait collection.
- Scope all changes and claims. Read-only evaluation never authorizes repair. Known legacy violations are reported, not silently blessed or broadly refactored.

These are guardrails, not substitutes for the detailed conditions and exceptions in the canonical references.

## Required reading by task

Read each listed section **in full before the relevant action**. Follow its cross-references when their stated condition applies; do not skim arbitrary excerpts or treat a reference as optional because it is not initially loaded. Preserve existing coherent mature layouts without unauthorized mass moves.

| Trigger | Required canonical sections |
| --- | --- |
| External target or characterization | [External targets](../references/configuration.md#external-targets) governs transport, prerequisites, lifecycle and evidence wherever in-process instructions assume internal access |
| Semantic audit, review, or resolving issues during authorized changes | [Finding resolution](../references/resolution.md), including prior decisions and escalation |
| New/changed behavior or specification-only test design, before support/implementation design | [Contract-first test-first workflow](../references/contracts.md#contract-first-test-first-workflow), [Requirements-first business cases](../references/contracts.md#requirements-first-business-cases) |
| Write/change/review contract cases or expected truth | [Scope and invocation](../references/contracts.md#scope-and-invocation), [Scenario matrix](../references/contracts.md#scenario-matrix), [Test shape and assertions](../references/contracts.md#test-shape-and-assertions), [Naming and layering](../references/contracts.md#naming-and-layering), [Parametrization](../references/contracts.md#parametrization), [Errors and matchers](../references/contracts.md#errors-and-matchers), [Failure signaling](../references/contracts.md#failure-signaling) |
| Semantic write/develop/repair/review/audit | [Reconciliation protocol and applicability](../references/reconciliation.md); its structural-preservation path is the only narrow alternative to full scoped reconciliation |
| Create/move/rename tests, change case set, inspect coverage/layout, or claim conformance | [Operation coverage and layout](../references/contracts.md#operation-coverage-and-layout), [Layout-role pass](../references/reconciliation.md#layout-role-pass) |
| Explicit repetition, WebSocket, performance double/runtime probe, or validation | Corresponding full [Idempotency](../references/contracts.md#idempotency-contracts), [WebSocket](../references/contracts.md#websocket-contracts), [Performance doubles](../references/contracts.md#performance-doubles), or [Validation](../references/contracts.md#validation) section |
| Fixture/support API, test-owned protocol/outcome types, composition, configuration overrides, dependencies, scopes, async runtime, or cleanup | [Scope and invocation](../references/contracts.md#scope-and-invocation), then [fixtures.md](../references/fixtures.md) in full |
| Stored state, repositories/aggregates, generated data/builders, compound matchers, or time/TTL | [repositories.md](../references/repositories.md) in full |
| Environment provisioning, database binding/migrations, messaging, outbound Services, retries/timeouts, or waits | [infrastructure.md](../references/infrastructure.md) in full |
| Policy/coverage choices, missing/invalid config, onboarding, dependency changes | Applicable complete sections of [configuration.md](../references/configuration.md): Configuration, Managed skill dependencies, Coverage registry, Read-only discovery, Enforcement and drift, Mature suites and monorepos |
| Run analysis, evaluate diagnostics, or install managed tooling | [tooling.md](../references/tooling.md) in full |
| Review/audit or final conformance evaluation | [review-checklist.md](../references/review-checklist.md), then its applicable canonical sections |

## Workflow and audit

Use the operation-specific skill; do not duplicate its procedure here. Full reconciliation requires authoritative forward/reverse evidence and all five status counts; deterministic tooling alone cannot prove semantic completeness or test-first chronology. Green structural repair uses the expressly limited preservation route and makes no coverage-completeness claim. Follow [tooling.md](../references/tooling.md) for complete-owning-component/shared-support scopes; reserve unscoped semantic audit for explicitly requested full-suite work.
