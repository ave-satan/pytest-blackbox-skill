# Project policy and onboarding

## Contents

- [Policy levels](#policy-levels)
- [Configuration](#configuration)
- [External targets](#external-targets)
- [Managed skill dependencies](#managed-skill-dependencies-o)
- [Coverage registry](#coverage-registry)
- [Read-only discovery](#read-only-discovery)
- [Enforcement and drift](#enforcement-and-drift)
- [Mature suites and monorepos](#mature-suites-and-monorepos)

## Policy levels

`pytest-blackbox` separates universal correctness constraints from project architecture:

- **M** is invariant. A project cannot configure it away.
- **D** has a recommended default but may be replaced by one coherent project-wide choice during onboarding.
- **O** is inactive until selected.

A D recommendation is advisory while unselected. Once a project records a D architecture choice, that choice is required locally; mechanically detectable disagreement is configuration drift, not an ignorable style warning.

## Configuration

Store confirmed choices in the nearest applicable `pyproject.toml`. Do not create `.pytest-blackbox.*`, a skill-local project file, or environment-variable-only policy.

[Audit decisions](resolution.md#reuse-decisions) are review evidence, not a second policy file. They cannot change configuration or waive an invariant.

Recommended new-project defaults:

```toml
[tool.pytest-blackbox]
config_version = 1
target = "in-process"
layout = "standard"
prefer_test_classes = true
test_concurrency = false
infrastructure = "existing-services"
compose_lifecycle = "disabled"
external_services = "intercept"
generators_backend = "faker"
```

Meaning:

- `target`: where the application runs. Default `in-process`; explicitly select `external` for a separate process, container or isolated deployment.
- `state_access`: how tests arrange and inspect application state. Omission derives `direct` for `in-process`, `public` for `external`. Both values work with either target. See [boundary rules](#external-targets).
- `layout`: `standard` uses the [predefined surface families and surface/area/operation roles](contracts.md#operation-coverage-and-layout), common category semantics, and concise behavior-specific filenames where common categories do not fit; `preserve` adapts to a coherent mature layout. Do not switch to `preserve` merely to silence a layout diagnostic or introduce configurable family aliases.
- `prefer_test_classes`: recommend TestClass grouping when several complete cases can reuse expensive preparation safely. It never permits splitting one case across methods.
- `test_concurrency`: `false` by default. When false, concurrent-execution guarantees are outside the suite's completeness boundary even if requirements mention them; sequential functional outcomes remain mandatory. Set it to `true` only by an explicit project choice, then test authoritative concurrency guarantees through independently committing application transactions.
- `infrastructure`: `existing-services`, `embedded`, or an established project-owned provider such as explicitly selected `testcontainers`. Every choice must remain protocol-compatible and create isolated logical resources. This choice provisions internal dependencies and is independent from external mock servers.
- `compose_lifecycle`: `disabled` by default; `enabled` preserves a consciously selected project-owned Compose lifecycle. This setting concerns Compose only and does not block Testcontainers.
- `external_services`: `intercept` by default; `testcontainers` uses containerized external mock servers; `mixed` assigns either backend to different external integrations when one backend is not suitable for all of them. Every mode exposes the same test-owned domain Service interface and is independent from the internal-infrastructure provider. In `mixed` mode the assignment is stable per domain integration across the suite, never selected per test case.
- `generators_backend`: `faker` by default or another confirmed generated-data backend hidden behind the project facade.

Do not configure invariant behavior such as black-box boundaries, one tested invocation outside explicit repetition contracts, no sleeping, real time bounds, or fixture privacy. For in-process targets keep in-process HTTP and ordinary-case transaction rollback outside the explicit concurrency carve-out. Do not configure individual fixture names, support module names, category filename aliases, operation-specific exceptions, or a per-Service backend map. Category names derive from the tested public behavior rather than project configuration. Mixed external-service routing belongs to coherent fixture composition and stays stable per external integration.

The policy table is strict: unknown keys are configuration errors rather than ignored extensions. This keeps misspellings such as `test_concurency` from silently selecting a default. Add new keys only with a supported plugin/configuration version; ordinary tool-specific tables elsewhere in `pyproject.toml` are unaffected.

The generator facade defaults to `tests.generators`. Preserve a mature project's coherent existing facade instead of adding a configuration key just to rename it.

## External targets

Choose one pair for the suite, not a policy per operation or protocol. Never infer
external execution or wider access from installed libraries, credentials, Compose,
missing sources or a blocked test. On a target change reconfirm the resulting
access, including any previously explicit `direct`. Neither option enables Compose,
selects outbound mocks, or grants access to production or shared customer data.

| Target | Public state access | Direct state access |
| --- | --- | --- |
| In process | Public prerequisites and observations; private fixture rollback | Repository arrange/inspection on shared rollback (default) |
| External | Public prerequisites and observations; isolated reset (default) | Repositories over isolated committed data; deterministic cleanup |

- **Public** means a supported contract, not unauthenticated access or a
  particular protocol. Use only necessary public prerequisites and reads
  through domain capabilities. A published ESB input, promised outbound
  message or exported S3 object qualifies; a private queue, cache entry,
  internal bucket or DB row does not, even via a documented vendor SDK.
  Private environment fixtures may provision, isolate and reset test resources,
  never smuggle in case data or inspect private results for the test.
- **Direct** additionally permits [repositories](repositories.md) for case
  preparation and checking contractual effects in authorized test stores.
  Never replace the action with a storage write, infer requirements from a
  schema or patch application internals. If public access cannot establish
  an expired record, report the gap and offer direct access; do not silently
  switch, freeze time or wait for expiry.

External execution uses real supported boundaries. Keep HTTP, JSON-RPC,
WebSocket, CLI, jobs, schedulers and message handlers in one suite. Use
protocol-specific clients, runners, Publishers and Collectors; preserve one
tested action and independent oracles. Do not import the target or bind it to
pytest's transaction. Deployment owns migration and topology bootstrap.

- Establish the public operation inventory, target build/version, isolated destination, test identities, downstream containment and [state reset](infrastructure.md#environment-lifecycle) before execution. Policy is not permission to contact production, use shared customer data or cause uncontrolled effects. Stop affected checks if isolation or authorization is unclear.
- Report inaccessible operations or effects as gaps. Direct access does not prove a private operation is a public contract.
- Distinguish documented expectations (cite the versioned source), observed behavior (record conditions and reproducibility), suspected defects (preserve the discrepancy), and approved changes (name the decision and new expectation). An observation may anchor a labeled characterization case; it does not amend a documented contract or authorize changing production. Resolve conflicts before promoting observations to required behavior.

## Managed skill dependencies (O)

During persistent onboarding, always ask once whether pytest-blackbox may install its baseline enhanced toolchain and later add missing Python packages required by tests it authors. A read-only automatic discovery handoff does not require this mutation-phase question or authorize installs. This capability is opt-in and cannot be inferred from existing dependencies. Record it by adding one key to the main policy table:

```toml
[tool.pytest-blackbox]
dependency_group = "dev-ai"
```

The key's presence enables the capability and names its destination; do not add a second boolean flag. For a new project, propose `dev-ai`. If a mature project already has a clearly dedicated AI/agent-tooling dependency group, show the evidence and offer to reuse it. Never silently select the general runtime, default, `dev`, test, or lint group. If the project's package manager cannot represent a separate named group, report that limitation and ask for a coherent alternative instead of falling back.

Before enabling enhanced analysis, confirm that the project can provide a managed Python 3.11+ environment for the plugin scripts. Otherwise report the limitation and use a separate compatible interpreter for fallback without changing the project's Python requirement.

Enabling this capability installs the baseline enhanced analysis toolchain documented in [tooling.md](tooling.md): Ruff, Packaging, PathSpec, and TOMLKit. This is a fixed capability implementation, not a speculative test dependency. Use the project-native package-manager command so the group, environment, and lockfile are updated coherently; then rerun discovery in auto mode. For later workflow-specific dependencies:

1. Confirm that `dependency_group` is active and identify the owning `pyproject.toml`.
2. Treat a compatible package already declared in any project dependency section as satisfied. Do not duplicate or move it merely to normalize layout.
3. Name the exact missing packages, destination group, and project-native package-manager command before mutation.
4. Use that command so `pyproject.toml`, the environment, and any lockfile change coherently. Never edit a lockfile by hand or upgrade unrelated packages.
5. Add only development/tooling packages needed to execute pytest-blackbox helpers or the generated suite—for example a pytest plugin, data generator, HTTP interceptor, or protocol test client. The pytest-blackbox plugin itself remains installed through its host marketplace and never belongs in the project's Python dependencies.

When the key is absent, dependency management is inactive: do not modify dependency declarations or install packages. Report the concrete missing dependency and offer to enable the capability through an exact confirmed `pyproject.toml` patch. Host or sandbox approval may still be required for the eventual package-manager command even when the project policy is enabled.

## Coverage registry

Public product HTTP/JSON-RPC/WebSocket operations, supported CLI commands and registered jobs, schedulers, and incoming-message handlers are always contract-bearing and always covered. Never add them to the registry and never request permission to omit them. Authentication, an `/admin` prefix, or framework generation does not by itself make a machine-consumable product API optional. A worker's registered handlers are covered this way; generic dispatch/acknowledgement/requeue runtime behavior is a separate non-contract surface unless intentionally selected. Broker topology and consumer/handler registration are not coverage surfaces at all: the in-process session fixture or external deployment owns production bootstrap. Neither topology nor registration receives a registry entry.

Classify operational endpoints by their promised behavior, not by their path.
A metrics endpoint with application-owned metric families, labels, or
aggregation promised to operators has an observable contract. Inventory its
registered methods and application-owned semantics independently of health
probes; tests of jobs that happen to update metrics do not exercise the HTTP
contract. A framework exporter with no application-owned promise does not
become mandatory just because it is registered. Do not mirror dependency
metrics or transport defaults; review ambiguous surfaces with the owner.

Internal operator-facing server-rendered views and forms are a narrow
policy-scopable exception, even when their framework synthesizes functional
GET/POST actions. A confirmed generalized SSR selector may use `standard` for
all matching workflows, `focused` for named business workflows, or `exclude`
for the class. For `focused`, name selected capabilities in the rationale, not
route/method identifiers: inventory all matching actions, test every
applicable action and promised outcome in each selected workflow, and report
unselected workflows as outside the agreed suite boundary rather than
`missing` or `covered`. An SSR choice cannot scope a separate JSON/JSON-RPC/
WebSocket product API or a registered background operation. An explicit task
to test or change an unselected SSR workflow brings that workflow into the
task boundary; reconcile it before writing tests or changing behavior.

After final operation discovery, compare each applicable registry selector and
accepted project-level exclusion with the mandatory boundary and the selected
SSR workflow boundary. Discovery is read-only and need not import the
application to guess this match. A valid internal-SSR `focused`/`exclude`
choice is not a conflict merely because the route is registered or functional.
If an exclusion also covers a mandatory product API, registered background
operation, or selected SSR workflow, show the exact project decision and
operation identities and ask for an authoritative scope decision before
changing affected tests or claiming completeness. Do not silently reinterpret
the selector, ignore the project decision, or record a per-operation exception.
Independent surfaces may proceed while this decision is pending.

Documentation-only endpoints, generated OpenAPI/Swagger/schema output, and documentation UIs are excluded without a registry entry: they accompany functional contracts but do not create them. Do not snapshot or test them through this suite. An endpoint that performs product behavior is not documentation-only merely because it is described in OpenAPI.

The registry contains decisions only for generalized classes of non-contract or ambiguous surfaces and the internal operator-SSR exception. The entries below are illustrative examples, not defaults to copy into every project:

```toml
[[tool.pytest-blackbox.coverage]]
selector = "health-probes"
decision = "focused"
rationale = "Operational status mapping only"

[[tool.pytest-blackbox.coverage]]
selector = "developer-debug-surfaces"
decision = "exclude"
rationale = "Not shipped in supported environments"

[[tool.pytest-blackbox.coverage]]
selector = "observability-bootstrap"
decision = "exclude"
rationale = "No separately selected application-owned runtime contract"
```

Allowed decisions are `exclude`, `focused`, and `standard`. A selector describes a surface class, namespace, visibility class, or operational role. Do not record HTTP method/path pairs, JSON-RPC method names, individual job names, or handler identifiers; that becomes per-operation micromanagement.

When discovery finds a policy-scopable surface:

1. Apply an existing generalized registry rule when it clearly matches.
2. If no rule matches, ask once about the new surface class and proposed depth.
3. Show the generalized registry entry before writing it.
4. Record the decision and rationale only after confirmation.

## Read-only discovery

If policy is missing, deterministic lint uses disclosed defaults unless temporary choices were supplied. For semantic assessment scan safely and confirm only material choices (e.g. concurrency and SSR workflows). Do not require persistent onboarding, offer installs or edit the project. Corrections require confirmed onboarding. Invalid configuration always fails closed: propose the smallest repair separately.

For confirmed temporary choices use a disposable TOML file outside the project with the standard `[tool.pytest-blackbox]` section. Pass [--temporary-policy](tooling.md#running-checks) and clean up afterward. Never include dependency_group, secrets or overrides of existing policy. If no temporary file is permitted, disclose that the CLI uses defaults and manually reconcile differences including conditional checks; do not claim it applied those choices.

User-requested onboarding/refresh follows the confirmed exact-patch workflow
in [discover](../skills/discover/SKILL.md), including the explicit managed
dependency O question. Mutating write/develop/repair workflows must finish
onboarding before test edits; temporary settings are an explicitly confirmed
alternative only when no pyproject exists, not silent permission to skip policy.
Any persistent write/install entered from a read-only task requires separate
authorization as well as policy confirmation/opt-in.

Run `scripts/discover_project.py <project-root>` when `[tool.pytest-blackbox]` is absent or the user requests a refresh. The script inspects filenames, Python imports, dependency declarations, pytest settings, and existing test layout without importing project code. Auto mode uses the bundled fallback until the O capability is enabled and its toolchain is available; enhanced mode then adds library-backed requirement parsing, package-manager evidence, and gitignore-aware file evidence without weakening the safety boundary.

Run plugin scripts with Python 3.11+ capable of parsing the project's syntax. Fallback uses only the standard library, including `tomllib`. For a Python 3.10 project use a separate compatible interpreter for discovery and keep pytest on the project runtime. If any scanned file cannot be parsed, discovery reports representative paths, fails and withholds the proposal until rerun with a compatible interpreter.

Discovery must not:

- read `.env`, credentials, tokens, key files, or secret-manager data;
- import or start the application;
- run migrations, Docker, Compose, Testcontainers, tests, or subprocess-backed project commands;
- connect to databases, brokers, caches, object stores, or external systems;
- modify `pyproject.toml` or any project file.

Discovery reports existing named dependency groups and proposes `dependency_group = "dev-ai"` separately from the default policy patch. Persistent onboarding must ask whether to enable it; include the key in the final patch only after confirmation. A declined O capability remains absent rather than being recorded as `false`.

The bundled scanner skips common secret-bearing Python filenames such as `credentials.py`, `secrets.py`, `tokens.py`, `keys.py`, and `private_keys.py`; it never prints source contents. If a project uses another sensitive naming convention, exclude that location from the scan or inspect it manually rather than broadening automated reads.

Treat output as evidence and a proposal, not authority. Show ambiguous facts and confidence. For persistent onboarding, confirm required choices and show the exact patch. When the existing policy is invalid, fail closed and withhold a replacement proposal until the listed errors are repaired; never reset unrelated valid choices to defaults. Because stdlib `tomllib` is read-only, let the agent apply the confirmed minimal patch so existing formatting and comments remain intact.

If no `pyproject.toml` exists, offer either a minimal new file or temporary confirmed settings for the task. Never silently create the file.

## Enforcement and drift

Audit output has two deliberately separate sections:

- deterministic diagnostics: `ERROR` for a mechanically proven M violation or active D contradiction, and `WARNING` for a non-binding D recommendation;
- semantic review: preserved `MANUAL` items, including every applicable `SEM*` requirement, which the static tool cannot prove;
- no result for an O capability that is not enabled.

`scripts/lint_suite.py` emits only deterministic diagnostics. `scripts/audit_suite.py` emits the same diagnostics plus semantic review. Both support bundled fallback/enhanced modes and repeatable test-path scopes, and use Ruff-like `path:line:column: CODE message` output; read [tooling.md](tooling.md) for mode, scope, and dependency details.

Examples:

- `prefer_test_classes = true` plus repeated expensive preparation may produce a warning because the opportunity is heuristic.
- `test_concurrency = true` requires semantic evidence that explicitly promised races use independently committing application transactions; `false` excludes concurrent execution from scenario completeness and produces no missing-concurrency finding.
- `external_services = "intercept"` plus confirmed Testcontainers mock-server code is configuration-drift error; `external_services = "mixed"` intentionally permits both external backends.
- A production-independent oracle remains manual review; AST similarity cannot prove semantic independence reliably.
- An absent `dependency_group` produces no dependency-management finding. A present but empty or general-purpose destination is configuration error; whether a custom group is genuinely dedicated remains manual review.

Do not promote uncertain heuristics to errors. Do not downgrade a mechanically proven invariant merely because the suite is mature.

## Mature suites and monorepos

Discovery scans and assessment-only requests stay read-only. The explicit full `audit` command includes [bounded corrections](resolution.md#authority) unless restricted, including in mature suites. Apply M rules to every new or changed test, record all known legacy violations, and do not perform a broad refactor without explicit authorization. Do not claim full suite conformance while known M violations remain.

Use the nearest `pyproject.toml` that owns the tested component. In a monorepo with several plausible owners, report the candidates and ask which one governs the work. A child component may override parent D choices, but M invariants never change.
