# Analysis tooling

Pytest Blackbox exposes two checks and one discovery command:

- `scripts/lint_suite.py`: mechanically provable diagnostics only;
- `scripts/audit_suite.py`: the same diagnostics plus every manual `SEM*` item applicable to the selected scope or complete suite;
- `scripts/discover_project.py`: read-only onboarding evidence and policy proposal.

All commands accept `--mode auto|fallback|enhanced`. `auto` is the normal mode. `fallback` never installs anything and uses only the standard library on Python 3.11+ (`tomli` is required on Python 3.10). `enhanced` requires the project to have opted in through `dependency_group` and uses the baseline toolchain. `--output-format concise|json` is available for lint and audit.

`lint_suite.py` and `audit_suite.py` accept repeatable `--scope <tests-path>` arguments. A scoped run indexes the complete suite so cross-file fixture/import analysis still works, but reports diagnostics at selected files/directories and emits semantic items only for intersecting contract surfaces. Include the complete owning component plus every changed shared-support path; add another component only when it is intentionally in task scope. Use paths relative to the project root or absolute paths inside its `tests/` directory. An invalid, missing, outside-project, non-Python file, or directory without Python modules fails closed. Omitting `--scope` keeps the complete-suite behavior.

## Baseline enhanced toolchain

Install these requirements together in the confirmed dedicated group:

```text
ruff>=0.16,<0.17
packaging>=24
pathspec>=0.12
tomlkit>=0.13
tomli>=2; python_version < '3.11'
```

Use the project-native command. Examples for a group named `dev-ai`:

```bash
uv add --group dev-ai 'ruff>=0.16,<0.17' 'packaging>=24' 'pathspec>=0.12' 'tomlkit>=0.13' 'tomli>=2; python_version < "3.11"'
poetry add --group dev-ai 'ruff>=0.16,<0.17' 'packaging>=24' 'pathspec>=0.12' 'tomlkit>=0.13' 'tomli>=2; python_version < "3.11"'
pdm add --group dev-ai 'ruff>=0.16,<0.17' 'packaging>=24' 'pathspec>=0.12' 'tomlkit>=0.13' 'tomli>=2; python_version < "3.11"'
```

Show the exact command before running it. Treat compatible requirements already declared anywhere in the project as satisfied; do not duplicate or move them. If the package manager cannot represent a named group, report that limitation instead of using runtime or general development dependencies.

Run enhanced commands with the project's managed interpreter so the confirmed
group is importable. For example, use `uv run --group dev-ai python ...`,
`poetry run python ...`, or `pdm run python ...` as appropriate; invoking an
unrelated system interpreter must not silently downgrade an installed toolchain
to fallback.

## Enhanced audit

Fallback retains the canonical policy diagnostics in both modes, including overlapping syntax, banned-API, database, loop, time, and wait findings; Ruff supplements these with compatible first-party pytest rules and deduplicated overlap. A failed Ruff invocation must not remove fallback findings. The allowlist excludes conflicting rules: never enable `PT003`, because explicit `scope="function"` is required for the transaction fixture despite generic pytest style. Project-specific/cross-file rules remain in the PBB checker; Ruff has no third-party rule API.

The enhanced runner invokes the installed Ruff through its supported CLI in isolated Python mode (`-I`), from a temporary non-project working directory, with plugin-owned configuration, explicit target files, no fixes/cache, no project ignore/exclude/noqa suppression, and no inherited Ruff/Python path overrides. It parses/validates Ruff JSON and fails visibly on tool errors rather than trusting project-local executable/module shadows. Both engines inspect the same selected Python files without project suppression hiding M violations; overlapping diagnostics are deduplicated without weakening fallback ownership. Do not patch Ruff, use internal Rust crates, or replace the project's ordinary Ruff configuration. The project's own `ruff check` remains separate.

Pytest Blackbox keeps deterministic cross-file/fixture rules in its own Ruff-like checker. In particular:

- `AST002` warns on assertions indexing distinct literal sibling keys of one observation, not on independent status, headers and body. Confirm the parent actually represents one compound result.
- `PAR001` routes unresolved rows to review; local list/tuple constants, compatible concatenation and unpacking are checked without executing project code.
- `LOOP001`/`LOOP002` use AST context in both modes. Standalone script guards and their sole local main entrypoint are candidates for separate process ownership, not a path exemption.
- `ENV002` checks subprocess calls, not imports. Explicit enabled Compose lifecycle argv under `tests/environment/` is distinguished from shell or arbitrary commands. Unknown argv needs review. Verify external CLI invocations against the actual public command and runner safeguards before classifying a subprocess warning.
- `DEP001` rejects an import from broad or sibling test support into a narrower `test_*` group;
- `ENC001` rejects a public support class method calling a collaborator's private member, whether that collaborator is stored on `self` or received locally; calls to the class's own private methods and private implementation classes remain allowed. Other ownership shapes stay under `SEM011` rather than becoming heuristic errors;
- `FIX005` rejects direct repository state mutation inside a public capability fixture such as a client, transport, worker, runner, publisher, collector, scheduler, or job fixture. Baseline creation moves to a private cohesive context; special transitions stay visible in test arrange.
- `FIX006` rejects explicit public classes and functions (including dataclass support types) in modules under `tests/fixtures/` with no recognized fixture declaration or pytest registration. It is not a missing-decorator rule: private composition details, direct fixture registration, and modules named in literal `pytest_plugins` registrations are not flagged by this check. Mixed modules, nonstandard registration, and the actual owner still require `SEM011`.
- `STR007` rejects a collected `test_topology.py`: production messaging topology belongs to private session bootstrap, not the test surface.
- `STR008` reports a first-level test group outside the standard surface vocabulary: API/JSON-RPC families with optional lowercase alphanumeric snake-case qualifiers, or exact CLI (`test_cli`), jobs, schedulers, consumers, workers, and health families. It is an error under configured `standard`, a warning under the unconfigured default, and absent under `preserve`. Existing forbidden infrastructure/application groups keep `STR004` without a duplicate `STR008`.
- `STR009` reports nested test directories under `test_health` in standard layout; opt-in probes belong directly in that group. It uses the same configured-error/unconfigured-warning boundary. Structural presence follows default pytest name prefixes/file patterns or statically known `python_*` overrides in unambiguous pyproject ini options, excluding fixtures and literal `__test__ = False` opt-outs. Competing/dynamic collection configuration and custom collector hooks require real collection evidence; the checker does not import projects or emulate pytest discovery. Helper modules still receive support checks. Child-domain meaning and actual entrypoint ownership remain semantic questions.
- `MIG001` rejects a collected test that directly invokes Alembic's upgrade/downgrade API or a test-environment migration lifecycle helper. Its correction is to remove the standalone migration test, not relocate its legacy-data setup or before/after assertions into a fixture. Fixture-owned bootstrap and reversal only run migrations and surface lifecycle failures; runtime backward-compatibility, when promised and arrangable in the migrated environment, remains a separate public-boundary contract.
- `WS001` rejects an empty WebSocket connection context in a collected test; accepted/denied/close lifecycle must be a natural value asserted through the test-owned adapter.
- `VAL001` rejects parametrized expected status or a literal/`lambda`-returned `None` error sentinel in `test_validation.py`; acceptance and rejection belong to separate homogeneous functions with their outcome asserted directly. Less mechanically obvious mixed outcome shapes remain under `SEM012`.
- `LOOP003` rejects explicit non-session pytest-asyncio loop defaults, test markers, and async-fixture loop scopes when their asyncio ownership and configuration are statically established. Import aliases and effective class/module markers are recognized; fixture cache scope is not loop scope. Dynamic/ambiguous scopes, competing configuration files, sync-only suites and AnyIO-only cases are not inferred into violations; omitted defaults still require `SEM019` review.
- `BOUND001` warns on explicit raw HTTP SDK client fields in public support facades, including classes whose names do not end in `Client`. It recognizes proven HTTP client annotations/construction; Protocol/runtime indirection and public properties require `SEM011` review rather than guessing types.

These diagnostics intentionally prove only the visible structural violation. They do not replace semantic review of protocol type minimality, fixture naming, or whether an apparently baseline state is actually scenario-specific.

Collection-sensitive rules share one static collected-node model, including
module/class/function opt-outs and inherited test methods. It is not a second
pytest collector: dynamic/custom collection remains a real-collection evidence
requirement. Semantic reminders retain every independent detected surface owner,
including repeated nested scheduler/worker/consumer owners; one convenient
ancestor must not erase a separately owned applicable `SEM*` evaluation.

For layout, `SEM001` also requires the [layout-role pass](reconciliation.md#layout-role-pass): actual public invocation/registration evidence and a final collected node per affected terminal must justify surface, optional domain area, operation, and category ownership. A canonical-looking path cannot close that item. Report unresolved role evidence as a conformance blocker separately from coverage status; do not relabel an arbitrary grouping just to clear `STR008` or switch policy to `preserve` without an explicit decision.

## Semantic review

Read [inline decisions](resolution.md#reuse-decisions) in the selected code.
The bundled tools match `# noqa: CODE reason` by exact code and physical
line. Matching warnings and local manual tasks leave concise output and
active counts. Errors always fail; `--strict` also fails on active warnings.
Review tasks never affect exit status. Lint does not collect manual tasks.

Use `--output-format json` to inspect the selected scope:

- `diagnostics` holds errors and active warnings.
- `semantic` retains open local review tasks and the agent's aggregate
  `SEM*` checklist. `summary.semantic` is their total, split into
  `summary.local_review` and `summary.checklist`. Neither is a defect count.
- `annotated` holds matching records with severity and `noqa_reason`;
  `summary.annotated` counts them. The CLI checks syntax, not the truth
  of a reason. Verify it against the relevant evidence. Local semantic
  decisions live in source and never clear a whole `SEM*` item.

If the project's own Ruff flags an unknown code (RUF102), propose adding
only the affected codes to its existing `lint.external` list, for example
`external = ["CALL002"]` under `[tool.ruff.lint]`. Preserve existing entries;
do not change configuration without authorization or disable lint rules.

Treat the CLI as a read-only producer of evidence. The agent
applies [finding resolution](resolution.md) before reporting outcomes.
Classify `CALL002` by actual tested action vs necessary public-mode setup,
observation and contractual repetition. For dynamic parameter rows inspect
the final collected IDs and values when authorized; without sufficient
evidence leave review pending, not failed. Do not inline reusable data just
to remove a review prompt. Verify separate-process ownership for loop
entrypoints and the actual command, authorization and cleanup of Compose
wrappers. Compose consent does not grant arbitrary shell execution.

`SEM006` also reconciles the requirements-derived business-case foundation and
later authoritative additions against domain test nodes. Validation, access,
and technical-error coverage cannot substitute for required business outcomes;
domain rejections stay with their rule. Protocol-only and dedicated-aspect
categories keep their existing ownership. This reviews the resulting cases,
not whether they historically preceded implementation: only workflow execution
evidence can establish that order.

Manual tasks never appear in `lint_suite.py`. In concise output, `audit_suite.py` lists active local tasks under `Local review tasks (not confirmed findings)` and `SEM*` items under `Semantic checklist (not confirmed findings)`. Without scope, `SEM001` requires the complete operation/evidence matrix from final framework registrations and actions, policy-conflict review, plus bottom-up reconciliation of the final case set against category and terminal-component names; `SEM006` requires a separate complete-suite forward scenario/outcome pass. `SEM013` requires the reverse test-to-authority pass and explicit `covered`/`partial`/`missing`/`ambiguous`/`unsourced` counts, distinguishing required outcomes from tolerated risks. `SEM014` owns applicable scenario dimensions and counterfactual source-condition checks, especially actor isolation, time/TTL, and state across external-call or async phase boundaries. `SEM015` requires every covered row to distinguish all independently breakable positive, absent, preserved, and bulk/paginated artifacts using a complete relevant collection. `SEM016` traces every input and expected value back to independent test-owned data instead of production configuration/types/defaults/private algorithms. `SEM017` reviews baseline application-configurable retry/backoff defaults and hidden library timeouts. `SEM018` reviews public invocation boundaries versus direct internal helpers/coordinators/migration lifecycle calls and checks fixtures/environment code for hidden migration data-transfer assertions. With scope, these items apply only to the selected operations/components, and conditional scheduler/worker/WebSocket/validation items appear only when their surface intersects the selected paths. The agent still derives semantic truth from authoritative requirements and registration/source evidence—the path filter does not prove completeness by itself. `SEM010` reviews native-first assertions, explicitly named partial matchers, and the narrow ordered scalar-projection exception without binding policy to one implementation. `SEM011` reviews shortest truthful owner-relative names, canonical operations, typed domain results, response-oracle module/callable names, and support ownership boundaries across public domain-facing test support while allowing precisely named generic structural/protocol primitives. `SEM012` reviews per-field homogeneous acceptance/rejection parametrization without status/error sentinels or outcome branches. If the tests root is absent or cannot be inspected, the runner reports that structural blocker instead of pretending to emit a complete semantic checklist. Complete-suite `SEM002` enumerates every matching `focused` selector and its agreed selection/depth. For internal operator SSR, selected workflows require full contract evidence and unselected workflows are reported as scoped exclusions; conflict arises only when an exclusion reaches a mandatory product API/background operation or a selected workflow. Scoped workflows instead reconcile the selected operation against its applicable registry decision explicitly. `SEM003` follows schedulers; `SEM004` covers mandatory handler contracts independently from shared worker runtime; conditional `SEM008` covers selected shared runtime/settlement behavior and classifies observational probes separately from performance doubles; `SEM009` verifies that broker topology is a private session-bootstrap invariant rather than a collected test surface and has no inverse-topology teardown. `SEM005` follows detected WebSocket test support/surfaces and includes current-contract-only outcome projections plus Transport/Connection/Client ownership; `SEM007` appears only when `test_concurrency = true`. A clean deterministic section does not satisfy these items or prove coverage completeness. Test-first chronology is execution evidence owned by the `develop` workflow and is intentionally not inferred from the final tree.

Deterministic checks now also flag three common semantic-support leaks when their visible shape is conclusive: `ORC001` rejects production `Settings` values used to derive expected assertions/builders; `TIME002` rejects unconstrained expected-side date/time matchers; and `WAIT003` rejects messaging drains that request `fail=False` but silently inherit a positive library timeout. These checks prove only the visible form and do not replace the corresponding matrix review.

Neither bundled check imports project code, collects pytest, executes tests, or runs the project's own lint/type commands. The `audit` workflow invokes those separately when the environment and audit scope allow them; their results are evidence reconciled alongside, not hidden inside, `audit_suite.py`.

Resolve `MOCK001`/`MOCK003` against the mutation's actual target, not its tool
name. Scoped environment or temporary-working-directory setup may be valid
when it only configures real composition and is restored; it is not permission
to replace application code or time. Summarize equivalent cleared reminders
by their common fixture/target, separately from confirmed findings and
unresolved manual work.

`SEM019` traces effective resource ownership through fixture dependencies and
called factories/context managers: session infrastructure/migrations and one
pytest-asyncio loop, per-case rollback (external targets: isolated reset instead) and mutable state, and actual application and
database clock sources. A session-scoped factory may still rebuild resources
per case. Distinguish dated test data from a replacement for the application
clock and resolve calendar blockers using [Time-dependent artifacts](repositories.md#time-dependent-artifacts).
`SEM006`/`SEM014`/`SEM015` additionally distinguish regression nodes from manual
probes, isolate decisive conditions, and map each asynchronous task kind to
producer and executor artifacts. Generated control targets/context must be
asserted independently of the helper used to invoke their consumer. Layout
semantics and the reachable public API remain review decisions; arbitrary
name length, a folder name, or a class named `Bot`/`Storage` alone is not proof
of a violation.

The deterministic checker does not warn merely because a validation matrix with explicit boundaries lacks a randomized ordinary row: deciding whether the field is enum-only requires contract knowledge. Enum matrices intentionally use every allowed member instead. The semantic contract review remains responsible for distinguishing enums from incomplete non-enum matrices.

## Enhanced discovery

First onboarding can always run fallback discovery. After opt-in and installation, auto mode uses Packaging for requirement parsing, PathSpec for gitignore-aware evidence, and TOMLKit for project metadata. Enhanced discovery preserves the same read-only boundary: it does not import project code, start infrastructure, execute project commands, or mutate files. Discovery fails closed and withholds its policy proposal when the active interpreter cannot parse any scanned Python file; rerun it through the project's compatible managed interpreter.
