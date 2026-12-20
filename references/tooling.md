# Analysis tooling

## Running checks

- `scripts/discover_project.py <root>`: [safe discovery](configuration.md#read-only-discovery).
- `scripts/lint_suite.py <root>`: deterministic diagnostics only.
- `scripts/audit_suite.py <root>`: same checks plus local and aggregate semantic prompts. Neither checker collects or executes tests, imports project code or replaces project lint/type checks.
- Plugin scripts require Python 3.11+ capable of parsing the scanned syntax. Keep pytest on the project's runtime. For Python 3.10 projects run the standard-library fallback with a separate compatible interpreter.
- Use `--mode auto` by default. Enhanced mode requires confirmed dependency management and a [compatible managed toolchain](#baseline-enhanced-toolchain). If that environment is unavailable, report the limitation and use `--mode fallback` explicitly. See [enhanced audit](#enhanced-audit) for diagnostic boundaries.
- Repeat `--scope <test-path>` relative to root or absolute inside tests. Indexing remains suite-wide. Select affected files/terminals and changed support for focused work; for a component audit include its complete directory and all used shared support. Omit scope only for a project-wide check. Invalid, missing, outside, non-Python or empty selections fail closed.
- For an untested component verify absence via inventory and collection, record missing cases, check only existing in-scope paths. If none exist report the CLI step unavailable; never substitute an unrelated path, fabricate tests or drop scope. A bad path alone is not proof of missing coverage.
- With no persisted section, pass agreed [temporary decisions](configuration.md#read-only-discovery) via `--temporary-policy PATH` (absolute or relative to cwd). No installs or persisted overrides.
- Evaluate prompts against the selected [depth](reconciliation.md#applicability-and-structural-preservation). Paths cannot establish semantic applicability; check undetected owners too. See [semantic review](#semantic-review) for manual tasks, inline reasons or JSON. Errors fail, `--strict` also fails active warnings. Review tasks never change exit status.

## Baseline enhanced toolchain

Install these requirements together in the confirmed dedicated group:

```text
ruff>=0.16,<0.17
packaging>=24
pathspec>=0.12
tomlkit>=0.13
```

Use the project-native group command with the quoted requirements above. Show the exact command before running it. Treat compatible requirements already declared anywhere in the project as satisfied; do not duplicate or move them. If the package manager cannot represent a named group, report that limitation instead of using runtime or general development dependencies.

Run enhanced commands with the project's managed Python 3.11+ interpreter so the confirmed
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

Use the [reconciliation routes](reconciliation.md#applicability-and-structural-preservation) for emitted SEM prompts, not a second procedure. SEM002 is suite-wide; check applicable SSR decisions directly when scoped. SEM007 depends on enabled concurrency. No final tree proves test-first chronology.

Deterministic checks now also flag three common semantic-support leaks when their visible shape is conclusive: `ORC001` rejects production `Settings` values used to derive expected assertions/builders; `TIME002` rejects unconstrained expected-side date/time matchers; and `WAIT003` rejects messaging drains that request `fail=False` but silently inherit a positive library timeout. These checks prove only the visible form and do not replace the corresponding matrix review.

Resolve `MOCK001`/`MOCK003` against the mutation's actual target, not its tool
name. Scoped environment or temporary-working-directory setup may be valid
when it only configures real composition and is restored; it is not permission
to replace application code or time. Do not list cleared prompts. Check real capabilities, not class names alone.

The deterministic checker does not warn merely because a validation matrix with explicit boundaries lacks a randomized ordinary row: deciding whether the field is enum-only requires contract knowledge. Enum matrices intentionally use every allowed member instead. The semantic contract review remains responsible for distinguishing enums from incomplete non-enum matrices.

## Enhanced discovery

First onboarding can use standard-library fallback discovery. After opt-in and installation, auto mode uses Packaging for requirement parsing, PathSpec for gitignore-aware evidence, and TOMLKit for project metadata. Enhanced discovery preserves the same read-only boundary: it does not import project code, start infrastructure, execute project commands, or mutate files. Discovery fails closed and withholds its policy proposal if any scanned Python file cannot be parsed; rerun with a compatible interpreter for the selected mode.
