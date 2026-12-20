# Contracts and test cases

## Contents

- [Scope and invocation](#scope-and-invocation)
- [Contract-first test-first workflow](#contract-first-test-first-workflow)
- [Requirements-first business cases](#requirements-first-business-cases)
- [Scenario matrix](#scenario-matrix)
- [Semantic reconciliation](reconciliation.md)
- [Idempotency contracts](#idempotency-contracts)
- [WebSocket contracts](#websocket-contracts)
- [Performance doubles](#performance-doubles)
- [Test shape and assertions](#test-shape-and-assertions)
  - [Expected response builders](#expected-response-builders)
  - [TestClass exception](#testclass-exception)
- [Naming and layering](#naming-and-layering)
- [Parametrization](#parametrization)
- [Validation](#validation)
- [Operation coverage and layout](#operation-coverage-and-layout)
- [Errors and matchers](#errors-and-matchers)
- [Failure signaling](#failure-signaling)

## Scope and invocation

Integrate real composition and infrastructure but check one public operation's input, outcome and direct artifacts. Test-owned protocol types project only current promises, never speculative SDK fields.

Use supported production composition entrypoints to run the application. Public production types are only for required invocation arguments/results or actual annotations. Independently encode inputs, decode outputs and build expectations from strict test-owned wire contracts. No production DTOs, defaults, validators or codecs in the oracle.

An ordinary test performs exactly one tested public invocation:

- one HTTP request (in process unless [external](configuration.md#external-targets));
- one WebSocket handshake when handshake behavior is the case, or one client command after an accepted connection when message behavior is the case;
- one supported CLI command, job or scheduler/worker invocation;
- one incoming-message publication through the real test broker path.

Fixture lifecycle, repository arrange/inspection, Service plans and completion synchronization are not tested calls. Repeat only the minimum required by authoritative idempotency, replay, duplicate delivery, rate-limit, retry or other explicit sequence promises. Concurrency additionally requires `test_concurrency = true`. When disabled, exclude races from completeness findings but still cover sequential outcomes. Names, implementation guards and desirable properties are not authority. During review trace every repeated action to its promise internally. Report unsupported or ambiguous cases; request decisions as needed. Read-only work never removes tests.

- Direct access: arrange via repositories, fixtures, configuration, builders and Services, never neighboring operations.
- Public access on either target: separate minimal necessary public prerequisites and observation reads from the tested action. No test repositories even for races; no journeys or hidden repeats.

Async dispatch proves synchronous response and exact queued task/message, never downstream worker execution. Test that boundary separately. Response completion may prove awaited broker acceptance; scheduled local tasks need public queue artifacts. Without deterministic completion for later work, report an observability blocker.

## Contract-first test-first workflow

For authorized application behavior changes, including defect fixes:

1. Draft [business cases](#requirements-first-business-cases) before inspecting implementation candidates. Build the [transient matrix](reconciliation.md) including changed, absent and preserved artifacts and reconciliation status. Resolve material ambiguity before encoding expectations; implementation defaults and framework output are not requirements.
2. Write all currently known scoped tests and support before changing production behavior. Separate categories, map each row to a test and verify collection once reachable.
3. Run focused tests. Record failing nodes and why they demonstrate wrong/missing behavior. Fixture, environment, syntax, import and oracle failures are not meaningful red.
4. An absent new public symbol or uniform unregistered/404 result shows only missing registration. Add only approved real registration/composition, rerun and obtain assertion-level red for remaining behavior. If all new cases pass unexpectedly, stop, confirm existing behavior and challenge checks against plausible mutations. Never manufacture failure or a no-op implementation diff.
5. Implement the smallest cohesive change satisfying the matrix without exposing internals, test-only entrypoints or weakening checks. Extend the catalog as requirements emerge and repeat red investigation before implementing each newly identified behavior.
6. Obtain focused green, run deterministic lint, scoped semantic reconciliation and proportionate broader checks. Refactor only while green, rerun affected checks and report reconciled results.

Keep a collected regression proving the affected state and outcome. Reuse an existing distinguishing case; a one-off reproduction or adjacent error code is insufficient.

For behavior-preserving refactors preserve a demonstrated relevant green baseline; no invented red. Report application defects in test-only work without changing production. Chronology requires execution evidence, not policy markers, plan files or configuration keys.

## Requirements-first business cases

From a specification or feature brief, present a readable initial catalog in the plan/update before support design or implementation. No running code or registrations required. Note unresolved operations/outcomes and ask for material decisions only. Maintain a transient matrix/report, not a permanent registry or mandatory plan file.

State source, actor, initial state/input, one public action, expected domain outcome and changed/absent/preserved artifacts. Start with normal value, then distinct rules, states and domain rejections. Insufficient balance is business logic, malformed amount validation, provider failure technical. Classify by promise, not status or error shape.

Under `standard`, use the operation's `test_business_logic.py` for domain cases. Keep complete independent nodes and named variations; prove full primary outcomes then only changed facts. Keep dedicated categories like `test_idempotency.py` and protocol-specific `test_connection.py`; never duplicate or invent business logic. Preserve coherent equivalents under `preserve`.

Plan applicable validation, access, technical errors and metrics separately before implementation. They neither replace business cases nor become optional. Require independent authority for source candidates and authorization for scope expansion.

## Scenario matrix

For new or changed behavior within scope, or full audits, derive observable partitions rather than line coverage. Apply [scenario dimensions](reconciliation.md#scenario-dimension-pass), [complete promise](reconciliation.md#complete-promise-pass), [independent encoding](reconciliation.md#independent-encoding-pass) and [counterfactual source](reconciliation.md#counterfactual-source-pass) in full. For isolated cases or repairs check impacted promises only; for structural changes preserving behavior verify preservation.

Distinguish missing/mismatched prerequisites and acknowledged no-ops when their
settlement or direct artifacts differ. Per-item dependency success/error
mapping follows [External HTTP Services](infrastructure.md#external-http-services).
Do not collapse outcomes merely because they share HTTP status, acknowledgement,
or a generic error envelope. Preserve exact cardinality and duplicate
multiplicity. A branch with no public difference needs no separate case; an
impossible/corrupt private state is not a contract unless requirements promise
tolerance for it.

## Idempotency contracts

Require authoritative operation identity and repeated-call or duplicate-delivery outcomes. Guards, unique keys, deterministic task IDs, retry capability and test names are insufficient. Apply [transition evidence](reconciliation.md#complete-promise-pass) in one `test_idempotency.py` case, normally two invocations:

1. Arrange one initial state and explicit identity. Invoke and verify the full primary response and artifact contract. Prebuilding a terminal state proves only a state partition.
2. Repeat with the same identity and specified payload relation. Verify terminal response/settlement and exact effects after both calls. For duplicate delivery prove both settlements and one handler effect; equal responses or an empty dead-letter queue alone cannot establish this.
3. Where preservation is promised compare complete relevant first and final state, including deadlines, targets, status, balances/versions and multiplicity. Sets or kind checks can hide duplicate or rescheduled work.

Never sleep. Extra phases, retries, concurrent replay (also requires opt-in), changed payload, failure consumption, retryable failures, expiry and windows require distinct promises and corresponding rows/cases. Stale-resource rejection is separate unless explicitly connected.

## WebSocket contracts

Distinguish route handshake/lifecycle (authorization, admission, negotiation, release and close) from commands identified by route, discriminator and meaning-changing subprotocol. Test only the handshake for admission. An authorized connection is setup for one command. Multiple frames require an explicit promise, e.g. invalid then minimal valid frame on the same connection to prove continuation.

Check required denials, frames, close codes/reasons, continuation and delivery artifacts. Descriptions, schemas and future plans are leads, not independent authority. Don't mirror equivalent internal exceptions.

Normalize documented pre-upgrade denial exceptions to typed outcomes. Propagate unexpected application, transport, parsing and cleanup exceptions unchanged. Reserve accepted-session context managers for post-upgrade tests:

```python
@dataclass(frozen=True, slots=True)
class AcceptedHandshake:
    pass


@dataclass(frozen=True, slots=True)
class DeniedHandshake:
    status_code: int
    body: object


HandshakeOutcome = AcceptedHandshake | DeniedHandshake


async def test_unauthenticated(chat_websocket_client):
    actual_handshake = await chat_websocket_client.handshake()

    assert actual_handshake == DeniedHandshake(
        status_code=401,
        body={
            "error": {
                "code": "auth.unauthorized",
                "message": "Authentication required",
                "details": {},
                "request_id": AnyStr(length_gt=0),
            }
        },
    )
```

Use distinct frozen variants and a union alias, not a nullable bag. Acceptance with no promised metadata uses a zero-field marker. Add only consumed contractual fields.

Keep generic SDK mechanics in `...Transport`, accepted sessions in `...Connection`, domain commands and defaults in narrow `...Client` adapters. Pass component-owned values explicitly; never import narrow adapters into broader fixtures. Race each in-process event wait against application task completion (`FIRST_COMPLETED`), preserving original exceptions. No sleeps or timeout polling.

Under `standard` prefer `test_connection.py` for accepted lifecycle. Separate access, validation, application errors and metrics when applicable. Classify commands independently. Use business files only for domain rules; no empty categories.

## Performance doubles

A performance double is a minimal typed fake/no-op implementation of an application-owned collaborator. It is a narrow performance exception, not permission to inspect or patch implementation details.

Use one only when all conditions hold:

1. It is injected through the same supported composition, DI, or configuration seam available to production composition—never `patch`, `monkeypatch`, or method replacement.
2. The replaced work does not create the response/artifact asserted by the current test and is not validation, authorization, mapping, serialization, transaction handling, publication, or persistence currently under test.
3. The real path already has separate contract/business-logic coverage. If that cannot be established, run the real implementation.
4. Removing the double changes only duration/resource use, never the observed result, errors, artifacts, or contractual ordering.
5. The test never asserts internal calls with `assert_called*`; doing so turns implementation interaction into the contract.
6. Fixture lifecycle isolates and resets the double for every case.

Prefer small typed doubles when savings are material; cheap work needs none. Outbound dependencies instead use domain Services with interceptors/mock servers.

For selected runtime behavior (FIFO, concurrency, settlement) lacking natural evidence, a private typed observational probe may signal entry/completion and record only runtime-visible events through supported production composition. Trace observations to authoritative promises. Reset per test; no sleeps, timeouts, private APIs or influence on scheduling/settlement decisions. Never replace a handler under test or assert probe results as handler evidence. Cover handlers separately through real paths. Report blockers if neutral observation is impossible.

## Test shape and assertions

Keep arrange, invocation and assertions visible. Direct-access example:

```python
async def test_contract(authorized_api_client, character_repository):
    character = await character_repository.create_available()

    actual_response = await authorized_api_client.get(PATH)

    assert actual_response.status_code == 200
    assert actual_response.json() == {
        "id": str(character.id),
        "name": character.name,
    }
```

Assert independent status, headers, body and stored artifacts directly. Use `actual`/`actual_*` and `expected`/`expected_*` for separately bound observations and expectations, domain names for arrange data. Never invent assertion aggregates or hide assertions in helpers.

Compare each natural compound value once. Closed primary contracts require exact complete equality, including unchanged stable PATCH fields. Prefer native dictionaries and ordered sequences; never discard duplicate multiplicity via sets. When order is not contractual use one-to-one `UnorderedList`. Reserve matchers for dynamic constraints, object comparison, structural semantics or materially better diagnostics.

Pass the entire observed value to an explicitly named partial matcher (`PartialMapping`, `PartialObject`, never a boolean flag) only for:

- variations/edges whose other stable fields have exact primary protection;
- intentionally extensible containers like HTTP headers where the declared subset covers every application-owned element.

Reject missing or mismatched required elements via literals/nested matchers; allow unrelated extras. If equality cannot delegate, normalize the complete container preserving protocol multiplicity. Never remove, overwrite or default actual fields.

For a focused derived property with item contracts protected elsewhere prefer native length, predicates or projections like `assert [item["id"] for item in actual_items] == expected_ids`. For HTML/SSR select application-owned view state (echoed IDs, action target, CSRF/controls, mixed outcomes) completely rather than snapshotting framework markup.

### Expected response builders

Keep one-off values inline. Extract pure functions only for reused identical complete contracts at their narrowest common owner. Use role-explicit modules (`responses.py` for HTTP/JSON-RPC, `events.py`, `frames.py` or preserved equivalents), not `helpers.py`, `builders.py` or entity-only names.

Name by actual artifact even after direct import: `<contract>_body`, `<contract>_headers`, `<contract>_response` only for complete typed responses, or exact event/frame/envelope names. No `expected_*` callable prefix.

Return one exact test-owned structure. Explicit variant overrides are fine; separate unrelated contracts rather than switching modes. No actual result input, production schemas/defaults/constants, state access, invocation or assertions.

### TestClass exception

Default to module functions. With `prefer_test_classes = true`, recommend a pytest class when several complete cases can reuse materially expensive identical preparation safely. With `false`, do not recommend grouping or flag missed opportunities. Never create a class for one case or cosmetic grouping. Only immutable behavior-independent machinery may be class/session scoped. This restriction does not apply to ordinary support classes.

One function-scoped case fixture arranges and invokes once before each method. Each method owns all assertions for its independent case. Never split observations, share mutable state or depend on execution order.

Example with direct access: a private class-scoped factory prepares immutable catalog machinery. Each method receives a fresh client bound to its case via that factory. This listing promises only available IDs.

```python
@dataclass(frozen=True)
class ListingCase:
    visible: CharacterRecord
    response: Response


@pytest.mark.parametrize(
    "create_hidden",
    [
        pytest.param(lambda repo: repo.create_unpublished(), id="unpublished"),
        pytest.param(lambda repo: repo.create_deleted(), id="deleted"),
    ],
)
class TestUnavailableCharacters:
    @pytest.fixture(scope="class")
    def _catalog_factory(self, _runtime_factory):
        return _runtime_factory.prepare_read_only_catalog()

    @pytest_asyncio.fixture(scope="function", loop_scope="session")
    async def actual_case(
        self, _catalog_factory, _application, character_repository, create_hidden
    ) -> ListingCase:
        visible = await character_repository.create_available()
        await create_hidden(character_repository)

        async with _catalog_factory.open_client(_application) as client:
            actual_response = await client.get(PATH)
        return ListingCase(visible=visible, response=actual_response)

    def test_excludes_unavailable(self, actual_case: ListingCase) -> None:
        assert actual_case.response.status_code == 200
        assert actual_case.response.json() == {
            "items": [{"id": str(actual_case.visible.id)}]
        }
```

## Naming and layering

Choose owners before writing, then recheck final collected IDs bottom-up whenever cases change. Parameter IDs name variants, functions the remaining rule, files the narrowest shared category, directories the surface and single terminal operation. Fix stale owners rather than writing sentence-length functions. Inspect `and`/`or` for unrelated promises; multiple direct artifacts are legitimate.

- Primary business contract: `test_contract`.
- Other business rules: short observable verb phrases such as `test_excludes_unavailable` or `test_preserves_order`.
- Access: `test_unauthenticated`, `test_authorized`.
- Errors: `test_not_found`, `test_conflict`, `test_dependency_unavailable`.
- Metrics: `test_emits_request_count`, `test_skips_failed_request`.
- Validation: `test_<field>_accepted` and `test_<field>_rejected`, or the same pair with a relationship name such as `test_date_range_*`.

Do not repeat the endpoint/component, category, HTTP method/path, `success`, `happy_path`, `works`, or Given/When/Then segments. Add qualifiers only to disambiguate contracts in one file.

Outside validation, put the general case first and give it the complete shared public contract. Later edge/variation tests arrange and invoke independently but assert only the fact that changes. This is assertion layering, never execution-order or state coupling.

## Parametrization

Use `pytest.mark.parametrize` for variations. Give every row a concise explicit condition/boundary ID via `pytest.param(..., id=...)` or complete `ids`; shared constants and composed rows must preserve readable IDs and independent values. No numbered labels, raw data or implementation names.

Supply actual inputs and varying outcomes, not keys decoded by branching, mapping or inspecting pytest IDs. Pass stable values directly or invoke same-signature factories during arrange. Direct-access example for an ID-only listing:

```python
@pytest.mark.parametrize(
    "create_hidden",
    [
        pytest.param(lambda repo: repo.create_unpublished(), id="unpublished"),
        pytest.param(lambda repo: repo.create_deleted(), id="soft-deleted"),
    ],
)
async def test_excludes_unavailable(
    authorized_api_client, character_repository, create_hidden
):
    visible = await character_repository.create_available()
    await create_hidden(character_repository)

    actual_response = await authorized_api_client.get(PATH)

    assert actual_response.status_code == 200
    assert actual_response.json() == {"items": [{"id": str(visible.id)}]}
```

Do not mix raw values and factories behind `if callable(...)`. Move a complex factory to the neighboring `payload.py`.

## Validation

In `test_validation.py` separate homogeneous `test_<field>_accepted` and `test_<field>_rejected` functions. Keep unrelated fields valid. Combine only defined relationships, using the relationship name. No classes merely for grouping.

- Accept a randomized ordinary value when appropriate and every meaningful valid boundary.
- Reject nearest representable outside values and required invalid shapes.
- For enumerations/discriminators accept every public member and reject at least one disallowed member. Public membership overrides generic representation limits. Keep useful invalid boundaries, never invent unregistered successes.

Assert fixed acceptance/status per function. Parameterize varying exact rejection errors, never acceptance sentinels, mixed outcomes or branches. Split distinct rejection contracts into narrowly named functions. Example for a minimum-length-only rule:

```python
@pytest.mark.parametrize(
    "name_factory",
    [
        pytest.param(random_valid_name, id="ordinary-valid-value"),
        pytest.param(lambda: "aa", id="minimum-length"),
    ],
)
async def test_name_accepted(api_client, name_factory):
    actual_response = await api_client.post(
        PATH,
        json=user_payload(name=name_factory()),
    )

    assert actual_response.status_code == 201


@pytest.mark.parametrize(
    ("name_factory", "expected_error"),
    [
        pytest.param(
            lambda: "a",
            {
                "field": "name",
                "code": "too_short",
                "message": "Name must contain at least two characters",
            },
            id="below-minimum-length",
        ),
    ],
)
async def test_name_rejected(api_client, name_factory, expected_error):
    actual_response = await api_client.post(
        PATH,
        json=user_payload(name=name_factory()),
    )

    assert actual_response.status_code == 422
    assert actual_response.json() == {"error": expected_error}
```

Check only acceptance signals or exact validation errors. Match dynamic leaves on the expected side; fix contractual location, boundary, code and message. If forbidden effects could precede rejection, add one focused absence case, not an assertion per invalid row. [Performance doubles](#performance-doubles) may suppress unrelated expensive work only, never acceptance logic.

## Operation coverage and layout

For isolated cases and repairs inspect impacted checks; for behavior-preserving structural work verify preservation. For new/changed behavior inventory the selected scope; for full audits inventory the entire reachable/registered surface. Inspect final registrations including mounted, hidden, gated, operational and background candidates, synthesized framework/admin actions and separate confirmation GET/mutation POST. For [external targets](configuration.md#external-targets) use versioned public inventory and flag inaccessible evidence.

Apply [Coverage registry](configuration.md#coverage-registry) including mandatory product/background coverage, SSR choices, documentation exclusions, new classes and conflict gate. Valid SSR choices never exempt independent APIs/jobs. A generalized `focused` rule inventories its entire matching surface before selection; cover selected SSR actions/outcomes fully and other classes at agreed depth. Report selections and exclusions accurately.

For new/changed behavior or full audits build the [transient matrix](reconciliation.md): applicable rule/depth, terminal owner, primary node, categories and authoritative outcomes. Apply both directions and scenario passes. Operation presence alone cannot prove outcome coverage. Never persist operation inventories in configuration or registries.

For ordinary product endpoints, identity is `HTTP method + path template`. For JSON-RPC endpoints, identity is `HTTP method + JSON-RPC method`; the shared transport path is not the endpoint identity. For WebSockets, the route handshake/lifecycle is one identity and each client command is `route + subprotocol when contractual + message discriminator`. Operational health/liveness/readiness probes are excluded from the product-contract mapping and governed by the exception below.

Under the standard layout, map every contract-bearing product operation one-to-one to a terminal directory:

```text
POST /api/v1/auth/token       -> test_api_v1/test_auth/test_issue_token/
GET  /api/v1/users/{user_id} -> test_api_v1/test_users/test_get_user/
POST + JSON-RPC users.create -> test_jsonrpc/test_users/test_create_user/
WS /api/v1/chat              -> test_api_v1/test_chat/test_chat_websocket/
WS /api/v1/chat + chat.send  -> test_api_v1/test_chat/test_send_chat_message/
```


Three directories below `tests/` is the standard-layout maximum: public surface, optional domain area, terminal operation/component. Every test-hierarchy directory starts with `test_`. Root support packages such as `fixtures/`, `environment/`, `repositories/`, `messaging/`, `services/`, `cmp/`, and `generators/` are not test groups.

For `layout = "standard"`, choose the first-level surface from this vocabulary:

| First-level directory | Owning public entrypoint |
| --- | --- |
| `test_api` or `test_api_<qualifier>` | HTTP operations and WebSocket routes/commands; selected operator SSR actions also belong to their API surface |
| `test_jsonrpc` or `test_jsonrpc_<qualifier>` | JSON-RPC operations, not the shared HTTP transport route |
| `test_cli` | Public command or subcommand contract (arguments, exit status, output and promised effects) |
| `test_jobs` | Directly invokable jobs, including jobs merely launched via CLI |
| `test_schedulers` | Registered scheduled tasks and their selected registration contract |
| `test_consumers` | Incoming-message/event handlers, including bot updates |
| `test_workers` | Explicitly selected shared worker/runtime behavior, never a substitute for individual handlers |
| `test_health` | Opt-in operational probes under the flat-layout exception below |

Qualify API/JSON-RPC by version, visibility or distinct surface with nonempty lowercase alphanumeric snake-case segments, no doubled/trailing underscores. Classify by public invocation, never implementation, transport, direction or effect. A consumer emitting HTTP stays a consumer. Shared implementations do not merge distinct operations; a CLI launcher alone doesn't duplicate a job.

Use only real domain areas as optional organization. Categories are files, not substitute operation directories. Check [layout roles](reconciliation.md#layout-role-pass) from entrypoints and collected nodes; spelling alone cannot distinguish a resource named `test_errors` from an error grouping. Request policy decisions for unsupported families.

For instance, `test_api_v1/test_chat/test_chat_websocket/test_connection.py` covers connection behavior. `test_api_v1/test_chat/test_send_chat_message/test_business_logic.py` covers the command's domain result. Do not combine these owners just because one socket carries both.

With `layout = "preserve"` retain coherent established vocabulary. Category aliases are not configurable. Correct misleading touched categories locally; broad unrelated moves require explicit authorization.

### Case categories

Choose every category filename by the public behavior it groups. The primary contract is not automatically business logic and belongs in the category that accurately names what it proves:

- business rules, domain outcomes, state transitions, retry, and business/config variants in `test_business_logic.py`, including validly shaped requests rejected by domain state such as insufficient balance;
- an explicitly promised idempotency/replay contract in `test_idempotency.py`;
- unauthenticated rejection and authorized access in `test_access.py` when protected;
- every public input in `test_validation.py`;
- application-owned transport, dependency, operational, and non-domain failures in `test_errors.py`;
- emitted/suppressed metrics in `test_metrics.py` when present;
- another cohesive public contract aspect in a concise `test_<behavior>.py`, such as `test_connection.py` for a WebSocket route or `test_registration.py` for an explicitly selected registration contract.

Group cohesive promises, not individual cases, parameters, implementation branches or persisted states. Recheck full membership after expansion: rename a broadened cohesive file truthfully or split independent aspects. Prefer precise existing terms. No generic success, happy-path, works, behavior, technical or empty files. Never substitute smoke, access, validation, workflows, neighboring operations or fixture startup for primary coverage. Infrastructure and startup are prerequisites, not `test_infrastructure/` or `test_application/`.

For example, `test_replay.py` becomes misleading if it also covers live delivery, retention and fan-out. Rename around delivery if these constitute one promise, or split by independently cohesive aspects. Do not group unrelated recovery, reporting and compatibility checks merely because one failure motivated them.

### Background operations

Each registered job, scheduled task and incoming handler requires its own terminal owner and primary test. Identify jobs/tasks by invocation and handlers by incoming contract plus public handler/route identity, regardless of shared processes, queues or modules:

```text
catalog_deletion job       -> test_jobs/test_catalog_deletion/
hourly economy settlement -> test_schedulers/test_economy_settlement/
media.deleted consumer    -> test_consumers/test_media_deleted/
```

Cover applicable business rules, configuration, validation, errors, direct artifacts, metrics and regressions per component. Distinguish reachable or explicitly tolerated handler states only by settlement or effects, including missing/mismatched prerequisites, acknowledged no-ops, preservation, lock ownership and TTL boundaries. No invented corruption or internal-call checks.

Cover selected shared dispatch, envelope rejection, unknown messages and settlement once in a dedicated runtime component, never instead of handlers. Require positive deterministic evidence per terminal policy: empty dead-letter queues cannot prove acknowledgement. Expose minimal typed settlement evidence, not raw deliveries. [Topology bootstrap](infrastructure.md#broker-topology-bootstrap) receives no tests, matrix rows or runtime choices.

For each in-process scheduler prove actual registered callback and trigger via supported composition/inspection. Wrapper calls and schedule DTOs miss wiring. Avoid live scheduler ticks racing manual invocation. For external schedulers use supported registration evidence or report inaccessible guarantees; job success never proves registration.

Only registry-selected health probes use the flat standard exception (`tests/test_health/test_liveness.py`, `test_readiness.py`), without operation directories, categories or product matrices. Invoke the real composed target via configured transport. Check only status/body and application-owned readiness, never infrastructure, retries, recovery or reliability.

An application-owned metrics endpoint follows [ordinary HTTP operation
ownership](configuration.md#coverage-registry), not the health exception.

## Errors and matchers

Put repeated expected error builders at the narrowest owning level: API-surface/group `errors.py` for shared envelopes, or terminal component `errors.py` for local ones. These ordinary modules do not use `test_` filenames and never contain fixtures or assertions.

An error builder accepts expected literals and returns an exact public structure. It never receives the actual result, sends a request, arranges state, queries repositories, catches unexpected exceptions, branches over unrelated schemas, or invokes `pytest.fail`.

Keep matcher classes under the single public `tests.cmp` interface. Matchers:

- implement pure `__eq__` and informative `repr`;
- enforce exact advertised types (`AnyInt` does not accept `bool`);
- support explicit constraints such as `length`, `length_gt/gte/lt/lte`, `gt/gte/lt/lte`;
- reject contradictory construction;
- contain no fixture, generator, clock, network, database, or application dependency.

Prefer native equality, length, membership and comprehensions. Use `OrderedList` only for useful composition/diagnostics and `UnorderedList` only for noncontractual order. Preserve length and duplicate multiplicity by one-to-one matching, never sets, heterogeneous sorting or greedy broad matches.

For dynamic DTOs compare the exact public attribute set recursively with test-owned `Object`, checking supplied contractual types. No production schema construction or codecs. Use explicit `PartialObject` only under [partial comparison rules](#test-shape-and-assertions). See [matcher invariants](repositories.md#compound-value-matchers).

## Failure signaling

Keep a reproduced product defect visible against the correct contract. Apply
the [known-defect rules](reconciliation.md#known-defects) before considering
any expected failure.

Use normal assertions for predicates and structures. Use `pytest.raises` only when the public boundary itself is exception-based. HTTP responses, WebSocket handshake denials, frames, close events, rejected messages, and other protocol outcomes remain values even when a third-party client initially represents them as exceptions; normalize those documented outcomes in the test-owned adapter. Use `pytest.fail("reason")` only when control flow reaches an explicitly forbidden branch that cannot be expressed clearly with a direct assertion.

Never manually raise `AssertionError`/generic exceptions merely to fail a test. Never catch an unexpected application/support exception and replace it with `pytest.fail`; let the original traceback propagate. Test-support cleanup may catch and re-raise unchanged with bare `raise` after cleanup.
