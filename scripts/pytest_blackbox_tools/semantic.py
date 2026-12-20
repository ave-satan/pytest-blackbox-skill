"""Semantic audit reminders that cannot be proven by static linting."""

from __future__ import annotations

from pathlib import Path

from .models import Finding, Policy


def _scoped_python_files(tests_dir: Path, scopes: tuple[Path, ...]) -> list[Path]:
    if not scopes:
        return sorted(tests_dir.rglob("*.py"))
    files: set[Path] = set()
    for scope in scopes:
        if scope.is_file():
            files.add(scope)
        else:
            files.update(scope.rglob("*.py"))
    return sorted(files)


def _has_websocket_surface(tests_dir: Path, scopes: tuple[Path, ...]) -> bool:
    for path in _scoped_python_files(tests_dir, scopes):
        parts = path.relative_to(tests_dir).parts
        if any("websocket" in part.lower() for part in parts):
            return True
    return False


def _has_validation_surface(tests_dir: Path, scopes: tuple[Path, ...]) -> bool:
    return any(
        path.name == "test_validation.py"
        for path in _scoped_python_files(tests_dir, scopes)
    )


def _named_surfaces(tests_dir: Path, *tokens: str) -> tuple[Path, ...]:
    return tuple(
        path
        for path in tests_dir.rglob("*")
        if path.is_dir() and any(token in path.name.lower() for token in tokens)
    )


def _intersects_scopes(path: Path, scopes: tuple[Path, ...]) -> bool:
    return not scopes or any(
        path == scope or path in scope.parents or scope in path.parents
        for scope in scopes
    )


def _semantic_path(root: Path, tests_dir: Path, scopes: tuple[Path, ...]) -> str:
    if len(scopes) == 1:
        return str(scopes[0].relative_to(root))
    return str(tests_dir.relative_to(root))


def _scope_has_token(tests_dir: Path, scopes: tuple[Path, ...], *tokens: str) -> bool:
    return any(
        any(token in part.lower() for token in tokens)
        for scope in scopes
        for part in scope.relative_to(tests_dir).parts
    )


def semantic_findings(
    root: Path,
    tests_dir: Path,
    policy: Policy,
    *,
    scopes: tuple[Path, ...] = (),
) -> list[Finding]:
    full_scope = not scopes or tests_dir in scopes
    semantic_path = _semantic_path(root, tests_dir, scopes)
    scope_label = "complete suite" if full_scope else "selected contract scope"
    inventory = (
        "versioned public inventory for the external target across all supported "
        "protocols (including HTTP, WebSocket, broker and CLI); label observed "
        "baselines separately and disclose unavailable internal evidence"
        if policy.target == "external"
        else "final framework registrations/actions and public CLI commands"
    )
    if policy.target == "external":
        lifecycle = "isolated external state with verified reset"
        direct_access = "isolated committed repositories with deterministic cleanup"
    else:
        lifecycle = (
            "session-owned migration/reversal and ordinary per-case rollback "
            "even without repository access"
        )
        direct_access = (
            "repositories sharing the ordinary application rollback boundary"
        )
    access = (
        "only necessary public prerequisites and public observations, including "
        "contractual ESB messages or S3 objects; no private state probes"
        if policy.state_access == "public"
        else direct_access
    )
    findings = [
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM001",
            message=(
                "For a narrow fix, trace only affected promises and nodes; "
                "apply relevant reminders without a full census or reporting "
                "irrelevant checks. For a completeness audit, reconcile a "
                f"transient contract-evidence matrix for the {scope_label}: "
                f"operation census from {inventory}, applicable policy "
                "depth and conflicts with accepted project exclusions, primary "
                "node/categories, and every application-owned observable "
                "outcome class within the active policy boundary; after the final case "
                "set is known, reconcile names bottom-up so each category covers all of "
                "its cases and each terminal component still maps one-to-one to its "
                "public operation/component rather than a stored kind or error category; "
                "cite public invocation/registration evidence and a final collected node "
                "for each affected terminal's surface -> optional domain area -> "
                "operation -> category roles; standard uses predefined surface families, "
                "preserve retains coherent equivalent owners; canonical names and clean "
                "depth/prefix lint do not prove role correctness, and unresolved role "
                "evidence blocks conformance claims separately from coverage status; "
                "short function/parameter names use full node ID context; distinguish "
                "documented application-owned metrics endpoints from health probes"
            ),
        )
    ]
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM006",
            message=(
                f"for completeness, map requirements forward for the {scope_label}: every "
                "in-scope operation, distinct public scenario/outcome, boundary, and "
                "direct artifact has a distinguishing collected node; required domain "
                "outcomes and rejections form the requirements-derived business-case "
                "foundation in test_business_logic.py or its coherent preserved/"
                "dedicated category, not access/validation/technical-error-only "
                "coverage; protocol-only operations do not invent business categories. "
                "Count required rows including missing ones, not test nodes. "
                "Reconcile the initial catalog and later authoritative additions "
                "without inferring test-first chronology from the final tree; registrations "
                "prove operation existence only, source branches reveal candidates "
                "only, one-off scripts/live acceptance do not replace regression nodes, "
                "and policy may scope non-contract surfaces, internal operator "
                "SSR, and configured concurrency without exempting mandatory product "
                "APIs or registered background operations"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM013",
            message=(
                "for completeness, reconcile every existing behavior test in the "
                f"{scope_label} back to a "
                "precise authoritative requirement; count covered, partial, missing "
                "and ambiguous rows separately from unsourced nodes and execution "
                "results. Verify explicit approval and target-specific reproduction "
                "for narrow strict xfails; remove on fix. Unresolved rows block "
                "completeness. Treat removed/disabled behavior, obsolete "
                "compatibility, documentation-only routes, accidental aliases, and other "
                "source-only expectations as contract drift rather than preserved truth; "
                "an accepted risk permits an adverse result but does not require it"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM014",
            message=(
                f"check arrange/invoke/observe feasibility per operation for the {scope_label}: "
                "access and distinct denials, validation, errors, metrics, actor/"
                "owner/namespace isolation, lifecycle state, compound identity, time/"
                "local-date/timezone/TTL, configuration, state captured before and "
                "revalidated after external calls, async dispatch/execution/delivery "
                "ownership, batches, authoritative repetition, and enabled concurrency; "
                "counterfactually identify which collected case fails if each observable "
                "source condition is deleted, inverted, moved across an external call, or "
                "scoped to the wrong actor; isolate decisive guards from masking filters, "
                "exercise each accepted action and contractual calendar boundaries, "
                "authority-source failures and read-before-act facts available only in "
                "the dependency. Expose hidden setup prerequisites and distinguish "
                "competing interpretations (UTF-8 bytes vs characters, ID vs name) "
                "without manufacturing a Cartesian product"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM015",
            message=(
                f"prove every covered row in the {scope_label} distinguishes all "
                "independently breakable promises: natural public response/settlement, "
                "exact created or changed artifacts, and every explicitly absent or "
                "preserved effect; for atomic bulk operations verify the complete "
                "result without inventing pagination; for paginated contracts "
                "inspect the complete relevant "
                "collection across a small supported page boundary, not a count "
                "and last item; challenge promised ordering and ties across pages; "
                "keep natural observations separate and never "
                "substitute internal-call assertions or a manufactured aggregate; map "
                "each task kind to separate producer/executor cases, including queued "
                "updates; compare complete interaction targets/context as well as labels; "
                "name the distinguishing assertion at the promised phase, before a "
                "later invocation can hide an early effect; trust clean single-call "
                "isolation; where preservation is promised prove nonempty state, "
                "deadlines, targets, status and multiplicity; observe "
                "external attempts when rejected duplicates leave no stored effect; "
                "verify promised restart/shutdown behavior across the real lifecycle"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM016",
            message=(
                f"trace inputs and expected values in the {scope_label} to independent "
                "test-owned data or authoritative literals; production Settings, DTOs, "
                "schemas, defaults, constants, codecs, registries, and private algorithms "
                "may compose invocation but never calculate boundaries/oracles; verify a "
                "production-only change cannot update actual and expected together; "
                "test-owned arrange helpers return independent values; use production "
                "DTOs only where the supported invocation requires them, never as "
                "the oracle; a helper-fabricated valid consumer request "
                "does not validate the actual producer artifact it stands in for"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM018",
            message=(
                f"verify collected tests in the {scope_label} invoke supported "
                "public application/job/worker/integration boundaries rather than "
                "internal coordinators, request builders, validators, or migration "
                "lifecycle APIs; also inspect fixtures/environment helpers for "
                "seeded old-schema rows or before/after migration data assertions "
                "hidden in bootstrap. Production types may annotate actual values "
                "or compose the public boundary but cannot become the tested stimulus"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM017",
            message=(
                f"inspect test-support library defaults and test configuration for the "
                f"{scope_label}: baseline application-configurable retry attempts, "
                "delay, backoff, and jitter must be disabled; retry-contract cases "
                "opt in explicitly, while apparently no-wait operations must not "
                "inherit positive timeouts or quiet windows; set zero when supported "
                "or the documented minimum otherwise and report unavoidable bounds"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM010",
            message=(
                "verify assertions start with native exact structures/operators and use "
                "matchers only for added semantics or materially clearer diagnostics; "
                "partial matcher names expose partiality instead of a boolean mode and "
                "remain limited to a focused variation/edge whose remainder is protected "
                "or an intentionally extensible natural container with a complete "
                "application-owned subset; pass the complete compound observation to such "
                "a matcher and do not delete/merge/overwrite ignored values; allow a "
                "native scalar projection such as ordered IDs only when that focused "
                "collection property is the case and complete item contracts are protected; "
                "normalize only the complete container when equality requires it, preserve "
                "contractual multiplicity, and keep closed primary values exact"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM011",
            message=(
                "verify every public domain-facing test-support class, fixture, "
                "callable, and module uses its "
                "role plus the shortest truthful domain action/target/state/outcome and "
                "cardinality, starting from canonical operations and adding only the "
                "smallest qualifier needed among siblings without repeating the owner noun; "
                "keep storage, transport, discriminator, caller-scenario, and optimization "
                "details and raw storage references private; keep base canonical CRUD "
                "available and forbid cross-component private-member access; "
                "trace the reachable API of aggregate fixture results so typed bags or "
                "properties do not expose runtime/SDK mechanisms; distinguish factories "
                "from their products and precise Service failure controls from ambiguous "
                "sibling operations; trace composed support even outside the diff: "
                "fixture modules own pytest composition, while ordinary clients/runners "
                "belong with their actual owners; "
                "generic structural/protocol primitives use precise abstraction-level "
                "names without child-domain defaults; reusable response-oracle "
                "builders live at the narrowest common owner in role-explicit modules "
                "and name the exact returned artifact (body, headers, or complete "
                "response) rather than a domain entity or generic expected_* role"
            ),
        )
    )
    findings.append(
        Finding(
            path=semantic_path,
            line=1,
            severity="MANUAL",
            code="SEM019",
            message=(
                f"trace effective resource ownership for the {scope_label} through "
                "fixtures and called factories/context managers: one pytest-managed "
                f"session loop for pytest-asyncio, {lifecycle}; "
                f"state_access={policy.state_access}: {access}; "
                "check repeated bootstrap cost, exclusive leases, reset and cleanup "
                "under reuse or parallel setup; compare same-seed node outcomes. A session "
                "factory must not hide per-test bootstrap. Inspect all clock sources: "
                "injected/accelerated clocks cannot replace real timestamp/TTL evidence "
                "or run against unrelated database time; explicit public business dates "
                "remain inputs, and immutable machinery never justifies sharing mutable "
                "applications or adding a persistent lifecycle registry"
            ),
        )
    )
    focused = sorted(
        selector
        for selector, decision in policy.coverage_rules
        if decision == "focused"
    )
    if focused and full_scope:
        findings.append(
            Finding(
                path=str(tests_dir.relative_to(root)),
                line=1,
                severity="MANUAL",
                code="SEM002",
                message=(
                    "focused selectors still require a complete matching-surface "
                    "census and their agreed selection/depth; for internal operator "
                    "SSR, fully test selected workflows and report unselected ones "
                    "as out of scope. Conflict only when an exclusion reaches a "
                    "mandatory product API, registered background operation, or "
                    "selected workflow: " + ", ".join(focused)
                ),
            )
        )
    schedulers = _named_surfaces(tests_dir, "scheduler")
    if any(_intersects_scopes(surface, scopes) for surface in schedulers):
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM003",
                message=(
                    "verify every registered scheduler contract observes actual framework "
                    "callback/trigger registration without a live-clock race"
                ),
            )
        )
    workers = _named_surfaces(tests_dir, "worker", "consumer")
    worker_selected = any(_intersects_scopes(surface, scopes) for surface in workers)
    if worker_selected:
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM004",
                message=(
                    "reconcile in-scope handler contracts independently from "
                    "shared worker runtime: cover distinct observable no-op/stale/preservation/"
                    "rejection outcomes without manufacturing corrupt states"
                ),
            )
        )
    whole_worker_selected = any(
        full_scope or any(surface.is_relative_to(scope) for scope in scopes)
        for surface in workers
    )
    runtime_selected = whole_worker_selected or _scope_has_token(
        tests_dir, scopes, "runtime", "settlement", "dispatch"
    )
    if worker_selected and runtime_selected:
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM008",
                message=(
                    "only when shared worker runtime behavior belongs to the selected "
                    "coverage boundary, reconcile dispatch/envelope/unknown-message "
                    "behavior; when settlement is selected, require a positive "
                    "acknowledgement/non-redelivery artifact; classify a supported "
                    "observational runtime probe separately from a performance "
                    "double and never treat its handler-domain result as handler coverage"
                ),
            )
        )
    topology_selected = whole_worker_selected or _scope_has_token(
        tests_dir, scopes, "broker", "messaging", "topology", "environment"
    )
    if topology_selected:
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM009",
                message=(
                    "apply the configured target boundary; verify broker topology is absent from the contract-test surface: "
                    "for in-process targets one private session/autouse fixture uses "
                    "real production bootstrap in an isolated namespace, propagates "
                    "setup errors, and "
                    "leaves no competing consumer; teardown deletes isolated resources "
                    "without a topology spec, broker-state comparison, test_topology.py, "
                    "or inverse-topology teardown"
                ),
            )
        )
    if _has_websocket_surface(tests_dir, scopes):
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM005",
                message=(
                    "reconcile WebSocket route handshake/lifecycle and every client "
                    "message discriminator; keep route behavior in a clearly named "
                    "connection/lifecycle category and command behavior in its own "
                    "component with categories chosen by behavior; verify "
                    "natural denial values, required close/non-terminal outcomes, "
                    "current-contract-only immutable outcome variants, explicit "
                    "Transport/Connection/functional Client ownership, narrow "
                    "fixture composition, and in-process application-task failure "
                    "propagation or external transport failure reporting"
                ),
            )
        )
    if _has_validation_surface(tests_dir, scopes):
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM012",
                message=(
                    "reconcile each validated field or contractual field relationship "
                    "as separate homogeneous accepted/rejected parametrized functions; "
                    "accepted rows own ordinary values, valid boundaries, and all "
                    "allowed enum/discriminator members, while rejected rows own "
                    "outside-boundary and invalid values plus exact varying errors; "
                    "assert each function's fixed outcome directly without parametrized "
                    "status, nullable error sentinels, or accepted/rejected branches"
                ),
            )
        )
    if policy.test_concurrency:
        findings.append(
            Finding(
                path=semantic_path,
                line=1,
                severity="MANUAL",
                code="SEM007",
                message=(
                    "test only authoritative concurrency guarantees and prove them "
                    "through independently committing application transactions; "
                    "sequential calls or one shared outer transaction are not evidence"
                ),
            )
        )
    return findings
