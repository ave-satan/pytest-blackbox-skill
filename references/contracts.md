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
- [Naming and layering](#naming-and-layering)
- [Parametrization](#parametrization)
- [Validation](#validation)
- [Operation coverage and layout](#operation-coverage-and-layout)
- [Errors and matchers](#errors-and-matchers)
- [Failure signaling](#failure-signaling)

## Scope and invocation

These are integration tests in composition and infrastructure but contract tests in scope. Enter through one public application boundary and verify only that operation's input, output/error, and direct artifacts.

Every test-owned protocol/outcome type, across HTTP, jobs, workers, messaging,
and other support APIs, is a minimal projection of the current public contract.
Do not expose dependency/SDK metadata or speculative optional fields merely
because an underlying library provides them. WebSocket outcome variants and
zero-field acceptance markers below specialize this universal rule, not its
scope.

Keep the test input/action (sometimes called the stimulus) and independently expressed expected truth (the oracle) independent from the implementation. Test support may import a supported public composition entrypoint to construct and run the application, job, worker, scheduler, or consumer. Public production types may be used only when that invocation API requires them or to annotate the actual value. Never instantiate a production request/response/envelope/DTO as expected data, inherit its defaults or validators, or pass actual output through a production codec/schema before comparison. Encode input, decode output, and construct expected structures through a strict test-owned view of the public wire contract so a production-side protocol change fails until the expectation is intentionally reviewed.

An ordinary test performs exactly one tested public invocation:

- one HTTP request (in process unless [external](configuration.md#external-targets));
- one WebSocket handshake when handshake behavior is the case, or one client command after an accepted connection when message behavior is the case;
- one supported CLI command, job or scheduler/worker invocation;
- one incoming-message publication through the real test broker path.

Fixture setup, repository arrange/inspection, external Service planning, application lifespan, and deterministic completion synchronization are not application invocations. Repeat the operation only when an authoritative public contract explicitly requires repetition—idempotency, replay, duplicate delivery, rate-limit sequences, or retry—and make the minimum calls needed. Concurrency additionally requires the active project choice `test_concurrency = true`. A method name, implementation branch, existing test name, or intuitively desirable property does not establish that contract. During review, list every multi-invocation case and the source of its promise; remove or request a product decision for unsupported repetitions.

With `state_access = "direct"`, do not call registration/login/another endpoint, a preparatory job, or an unrelated message to arrange state. Trust neighboring application contracts and prebuild prerequisites with repositories, fixtures, configuration, payload builders, and Services. With `state_access = "public"` on either target, separate necessary public prerequisites and observation reads from the one tested action; do not hide repeats or turn cases into journeys.

When an API dispatches asynchronous work, its direct contract ends at the exact queued message/task plus the synchronous response. Do not run the worker from the API test to prove the final state. Give the worker/job/handler its own contract test through its own public invocation boundary. Classify the dispatch completion contract before writing the test: response completion may synchronize an awaited broker acceptance; an explicitly scheduled local task needs a public queued-task artifact; genuinely later fire-and-forget work with no supported deterministic completion boundary is an observability blocker, not permission to race an immediate read.

## Contract-first test-first workflow

Use this workflow when the user asks to implement or change application behavior, including an authorized application bug fix. It applies to the requested behavior—not to an unrelated full-suite expansion.

1. Start with the requirements-first business cases below, without waiting for implementation or letting its branches define the case set. Identify the specified public operation and authoritative requirement; then build the bidirectional transient matrix defined in [reconciliation.md](reconciliation.md), including natural positive and negative artifacts and explicit reconciliation status. Reconcile available source/registrations after this initial requirements pass, not as a prerequisite to drafting it.
2. Resolve material product ambiguity before encoding an oracle. Do not use the current branch condition, DTO default, framework output, or a speculative desirable property as the requirement.
3. Write the complete currently known scoped black-box test set and support graph without changing production behavior. Map the business catalog to `test_business_logic.py` or its applicable dedicated category below, and keep validation, access, technical errors, and metrics separate. Keep inputs and expectations independent; map every planned row to a test and verify collection once the public boundary is available.
4. Run the focused selection and classify the red result. Record the failing nodes and why they prove missing/wrong behavior. Fixture, environment, syntax, import, and oracle failures are not acceptable red evidence when the public boundary already exists.
5. If every new case unexpectedly passes, stop. Verify that the behavior already exists and mutation-think the tests against plausible regressions; do not create a no-op implementation diff.
6. Implement the smallest cohesive application change that satisfies the complete matrix. Do not reveal internals to tests, add a test-only entrypoint, or implement one branch at a time by weakening the remaining tests.
7. Obtain green on the focused selection, run deterministic lint, run semantic audit/reconciliation, then run proportionate broader checks and refactor only while green. Rerun every check affected by refactoring before reporting the final reconciled state.

The initial catalog is not frozen. Extend it as requirements are clarified or
new contractually distinct cases emerge; add the case and seek its meaningful
red before implementing the newly identified behavior. If that behavior already
exists and the new case is green, apply the unexpectedly-green investigation
instead of manufacturing a failure. Never defer all business-case discovery
until code is written or retrofit expectations to make the implementation pass.

For a defect fix, the permanent regression must reproduce the affected public
state and outcome, not only an adjacent path with the same error code. Reuse an
existing collected case if it distinguishes the defect in that state; otherwise
retain a new collected case. A one-off reproduction is diagnostic evidence.

An entirely new importable job/worker/public symbol may initially produce a collection failure because the public symbol does not exist. Likewise, a new route or discriminator may make the whole matrix fail only with one coarse `404`/unregistered outcome. Treat either result as provisional evidence of missing registration, not evidence that the scenario oracles distinguish the behavior. Add only the approved real registration/composition skeleton, rerun, and obtain assertion-level red for the remaining response/artifact behavior before implementing it. Existing reachable boundaries should fail directly on their promised response or artifact.

For a pure refactor, first demonstrate a green relevant baseline and preserve it; do not invent a failing test. For a test-only request, a confirmed application defect may remain red and must be reported instead of silently changing production. Chronology is execution evidence, not a final-tree property: do not add a policy marker, test-plan file, or pyproject key merely to claim test-first.

## Requirements-first business cases

When a task starts from a specification, requirements, or a feature brief,
write a readable catalog of business cases before designing test support or
changing production behavior. No implementation, final registration table, or
working application is required for this pass. Use the specified public
operations; mark missing identities or expected outcomes as unresolved and ask
for material product decisions rather than inventing them.

Each case states the source requirement, relevant initial state/actor/input,
one public action, expected domain outcome, and direct changed/absent/preserved
artifacts. Cover the feature's normal value first, then its distinct business
rules, states, and domain rejections. For example, spending with sufficient
balance and rejection for insufficient balance are business cases; malformed
amount input is validation, and an unavailable payment provider is a technical
error. Do not substitute access, validation, or error-only coverage for the
feature's functional foundation. Show the initial catalog in the task's
plan/update before implementation, then keep it current in the transient
matrix/working report. Do not create a permanent registry or mandatory plan
file, or add an approval pause when the requirements are already clear.

Under `standard`, executable domain cases belong in the owning operation's
`test_business_logic.py`. They retain one complete case per node and named
parametrized variations; the primary case proves the complete natural outcome,
later variations only their changed facts. Keep dedicated promised aspects
such as `test_idempotency.py` in their existing categories rather than duplicate
them. Protocol-only operations still use their truthful category, such as
`test_connection.py`; never invent domain logic or an empty business module.
With `preserve`, retain the coherent existing equivalent.

Validation, access, technical/dependency errors, metrics, and other contract
aspects are planned and tested separately under their own categories. This
separation does not make them optional or defer their known cases until after
implementation. Classify by the rule being proved, not HTTP status or an
error-shaped response; domain rejections remain business cases. Additional
source candidates require independent authority before extending the catalog;
genuine feature expansion still requires authorization.

## Scenario matrix

Derive scenarios from observable contract partitions, not line coverage. Apply
the complete [scenario-dimension](reconciliation.md#scenario-dimension-pass),
[complete-promise](reconciliation.md#complete-promise-pass),
[independent-encoding](reconciliation.md#independent-encoding-pass), and
[counterfactual-source](reconciliation.md#counterfactual-source-pass) passes.
Those sections canonically define authority, identity/isolation, time/state/
configuration boundaries, async phases, exact batch/pagination evidence, and
source-only findings; use their full conditions, not just this summary.

Distinguish missing/mismatched prerequisites and acknowledged no-ops when their
settlement or direct artifacts differ. Per-item dependency success/error
mapping follows [External HTTP Services](infrastructure.md#external-http-services).
Do not collapse outcomes merely because they share HTTP status, acknowledgement,
or a generic error envelope. Preserve exact cardinality and duplicate
multiplicity. A branch with no public difference needs no separate case; an
impossible/corrupt private state is not a contract unless requirements promise
tolerance for it.

## Idempotency contracts

Apply the [transition evidence rule](reconciliation.md#complete-promise-pass)
to repeated actions, not to ordinary isolated single-call cases.

Idempotency is an explicit repetition contract, never a default quality assumption. Test it only when an authoritative product or wire contract names the operation identity and promises a repeated-call or duplicate-delivery outcome. Do not infer it from an implementation guard, unique constraint, deterministic task ID, retry-capable dependency, or a test name.

Use the smallest complete sequence—normally exactly two invocations—and keep it in one case:

1. arrange one initial state and bind the exact contractual idempotency identity/key;
2. invoke once and observe the normal complete response plus direct artifacts;
3. invoke again with the same contractual identity and the payload relation promised by the contract;
4. assert the promised second terminal response/settlement and exact artifact cardinality/state after both calls.

Prove absence of duplicate effects positively: exact row/message/object/ledger counts, unchanged versions/balances, or the natural equivalent. An equal second response or an empty dead-letter queue alone does not prove idempotency. For duplicate message delivery, prove both deliveries settle according to policy and the handler-owned artifact occurs once. Do not add sleeps, concurrency, retries, or a third call unless the contract distinguishes another phase.

When preservation is promised, capture the complete relevant persisted state
after the first invocation and compare it after the repeat, including deadlines,
targets, status, and multiplicity. Matching only kind/version or comparing sets
can hide a moved deadline or duplicate work. A different command against a stale
resource is a separate state-rejection case, not an extra phase of exact-repeat
idempotency unless the authoritative contract explicitly connects them.

A single invocation after arranging the already-final state proves only that state partition. It does not prove repeated-call idempotency because the operation never established the first result. Reuse the primary complete response/artifact oracle for the first invocation; do not weaken the idempotency case to `len(...)`, a discriminator/type check, or one balance field when a malformed stored terminal result could still pass.

If the contract defines changed-payload reuse, in-flight replay, failure consumption, retryable failure, expiry, or an idempotency window, give each distinct promised outcome its own parameter row/case. Otherwise do not invent those variants. Keep a cohesive idempotency contract in `test_idempotency.py`; do not hide it in generic business logic or split the first and repeated observations across tests.

## WebSocket contracts

Treat a WebSocket surface as two kinds of functional operation:

- the route-level handshake and connection lifecycle, including authorization, admission limits, negotiated subprotocol when contractual, connection release, and required close outcomes;
- each independently invokable client command, identified by route plus its public message discriminator (and subprotocol when that changes meaning).

Opening an already-authorized connection is transport setup for a command test, not a second tested operation. A route-level handshake test performs only the handshake. An ordinary command test sends one command. Send multiple frames only when a functional requirement explicitly promises continuity, idempotency, replay, ordering, duplicate handling, or another multi-frame behavior. For example, proving that a validation error is non-terminal requires an invalid frame followed by the smallest valid frame on the same accepted connection.

Inventory only current functional requirements. API prose, Swagger/OpenAPI descriptions, and schema registries may help a human locate behavior but are not the oracle and do not independently require tests. Test every required application-owned denial response, frame, close code/reason, continuation rule, and direct delivery artifact; do not mirror unimplemented future documentation or enumerate internal exception branches that collapse to the same public outcome.

Preserve natural wire semantics in test support. A pre-upgrade HTTP denial is a normal typed handshake result, not an exception invented by the adapter. Normalize a third-party client's documented denial exception at the adapter boundary when necessary; unexpected application, transport, parsing, or cleanup exceptions still propagate unchanged. Keep the accepted-session context manager for post-upgrade tests:

```python
@dataclass(frozen=True, slots=True)
class AcceptedHandshake:
    pass


@dataclass(frozen=True, slots=True)
class DeniedHandshake:
    status_code: int
    body: object


HandshakeOutcome = AcceptedHandshake | DeniedHandshake


async def test_unauthenticated(websocket_client):
    actual_handshake = await websocket_client.handshake(PATH)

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

Test-owned outcome types contain exactly the fields the current public boundary promises and the tests consume. When acceptance carries no contractual data, use a zero-field immutable marker instead of a nullable placeholder such as `subprotocol: str | None`. Add a negotiated subprotocol, headers, identifiers, or other metadata only when the current application contract exposes it. Model mutually exclusive shapes as separate frozen variants plus a union alias rather than one nullable bag; the alias is not a third runtime class. Prefer readable outcome-first names such as `AcceptedHandshake`, `DeniedHandshake`, and `HandshakeOutcome`.

Use distinct role names across layers: a generic `...Transport` owns target-appropriate SDK/protocol mechanics, an accepted `...Connection` owns one live session, and a functional `...Client` owns domain commands and defaults. The generic transport accepts only currently supported component-owned protocol values explicitly. Put route, discriminator, and domain conveniences in the owning narrow adapter; never hardcode a child contract in root/shared transport support or import that adapter back into a broader group fixture.

An in-process async adapter must not wait only on an output queue. Race the next protocol event against the application/runner task with deterministic `FIRST_COMPLETED` semantics and re-raise the task's original exception if it finishes first. This is completion signaling, not a wall-clock timeout; do not add sleeps or timeout-based polling.

Under the standard layout, `test_connection.py` is the recommended name for the route-level accepted connection and lifecycle contract. Keep authorization in `test_access.py`, input validation in `test_validation.py`, application-owned connection failures in `test_errors.py`, and metrics in `test_metrics.py` when applicable. The route component contains transport-facing connection behavior rather than a business rule, so `test_business_logic.py` would misstate its purpose. Independently invokable message-command components choose their own categories by behavior and use `test_business_logic.py` only when they actually prove domain rules or outcomes. Never create an empty category file.

## Performance doubles

A performance double is a minimal typed fake/no-op implementation of an application-owned collaborator. It is a narrow performance exception, not permission to inspect or patch implementation details.

Use one only when all conditions hold:

1. It is injected through the same supported composition, DI, or configuration seam available to production composition—never `patch`, `monkeypatch`, or method replacement.
2. The replaced work does not create the response/artifact asserted by the current test and is not validation, authorization, mapping, serialization, transaction handling, publication, or persistence currently under test.
3. The real path already has separate contract/business-logic coverage. If that cannot be established, run the real implementation.
4. Removing the double changes only duration/resource use, never the observed result, errors, artifacts, or contractual ordering.
5. The test never asserts internal calls with `assert_called*`; doing so turns implementation interaction into the contract.
6. Fixture lifecycle isolates and resets the double for every case.

Prefer a small typed fake/no-op to a generic mock object. Use the double when it materially improves suite time; it is not mandatory for cheap work. External outbound systems remain a separate boundary represented by a domain Service and a network interceptor/mock server.

An observational runtime probe is a different tool, not a performance double.
When selected shared worker/runtime behavior (for example FIFO, concurrency,
or settlement) has no sufficient natural public artifact, a test-owned typed
collaborator may be injected through a supported production composition seam
to signal entry/completion and record only those runtime-visible events. The
probe must not decide the scheduling/settlement outcome, replace the handler
whose domain behavior is under test, call private runtime APIs, or assert the
probe's own domain result as proof of handler correctness. Trace the observed
ordering/state to an authoritative runtime contract and cover every handler
contract separately through its real path. Keep the probe private to the
selected runtime component, reset per test, and use deterministic signaling
without sleeps or timeouts. If the required behavior still cannot be observed
without changing the implementation's decision, report an observability
blocker instead of calling the probe a performance optimization.

## Test shape and assertions

Keep arrange, invocation, and assertion visible:

```python
async def test_contract(authorized_api_client, character_repository):
    character = await character_repository.create_available()

    actual_response = await authorized_api_client.get(PATH)

    assert actual_response.status_code == 200
    assert actual_response.json() == {
        "id": str(character.id),
        "name": AnyStr(length_gt=0),
    }
```

Assert natural observations directly. A separately bound checked result is `actual` or `actual_*`; a separately bound expected value is `expected` or `expected_*`. Arrange-only entities retain domain names. Status, headers, body, database rows, and stored objects are separate observations and may have separate assertions. Do not rebind them to generic `result` or manufacture a dictionary/dataclass/tuple merely to combine them.

When one natural value is already compound, compare that entire value with one equality assertion. The primary contract compares the exact complete public value: a PATCH or partial input does not make unchanged stable response fields optional. Exact dictionaries enforce key sets; exact lists enforce length, order, and nesting. Do not split one response body/model/list into an assertion per member. Native Python is the default: use a dictionary for an exact mapping, a list for an exact ordered sequence, `len` for exact cardinality, and a direct predicate/comprehension for a focused property. Use a matcher only when it contributes dynamic constraints, order-insensitive multiplicity, partial-container semantics, object/DTO equality, or materially clearer compound diagnostics.

Partial structural comparison has exactly two valid scopes: a variation/edge case intentionally checking selected elements while the primary contract protects the rest, or an intentionally extensible natural container where the declared subset is the complete application-owned contract and framework/transport additions are not. HTTP headers are a common example of the second scope. Keep the observed compound value intact and compare it once with a pure structural matcher describing the required elements. The public matcher name must expose partial semantics—prefer `PartialMapping`/`PartialObject` or a coherent equivalent, never `Mapping(partial=True)`/`Object(partial=True)`. The matcher must reject a missing declared element, compare its value through literals or nested matchers, and permit unrelated elements outside the declared subset. Do not union defaults into the actual value, remove keys, or overwrite dynamic values merely to make equality pass. A closed primary response body/model/list remains an exact complete comparison.

A focused projection is different from partial structural matching: it asserts a single derived property of a collection rather than pretending to compare each whole element. When order of one already-protected field is the case, prefer `assert [item["id"] for item in actual_items] == expected_ids` to `OrderedList([PartialMapping(id=...) ...])`. Keep this exception narrow: the primary case still exact-compares complete items, and the projection must not become a way to omit unprotected stable fields from a primary contract.

Some natural containers implement equality without delegating to an expected-side matcher. Convert such a container in full to its natural normalized representation before comparison—for example, all HTTP headers to a mapping—without selecting only the asserted elements during conversion. Keep protocol-specific multiplicity when normalization would otherwise collapse it. This compatibility step does not authorize manufacturing a new aggregate or weakening the complete primary contract.

Do not convert a returned or stored collection to a set when duplicate multiplicity is observable. Compare the exact list/tuple when ordered, or use `UnorderedList`/an equivalent one-to-one matcher when order is not contractual. For rendered HTML/SSR, avoid whole-document snapshots of framework markup; parse or select the application-owned view fields and prove the complete relevant state, including echoed identifiers, action target, CSRF/control state, and mixed result/error partitions.

Keep short values inline. Expected-value builders and matchers keep semantic callable/class names rather than `expected_*`.

Do not hide assertions in helpers. Repeated expected structures become builders; reusable constraints become pure equality matchers. The test still contains a natural assertion such as `assert actual_response_body == user_profile_body(...)` or `assert actual_created == Matcher(...)`.

### Expected response builders

Keep a one-off expected response body, headers mapping, event, frame, or envelope inline. Extract an ordinary pure builder only when the same complete public artifact contract is reused. Put it at the narrowest common owning test surface in a role-explicit module: under the standard layout use `responses.py` for HTTP/JSON-RPC response artifacts, or a precise protocol artifact module such as `events.py`/`frames.py` when that is the natural public value. With `layout = "preserve"`, retain an existing equally role-explicit equivalent rather than moving unrelated support merely to adopt the standard filename. Do not use a domain-noun-only module such as `profile.py`, or vague `helpers.py`/`builders.py`, when the module's actual role is response-oracle construction.

The callable remains self-describing after a direct import and names exactly what it returns:

- `<contract>_body()` for a parsed response body;
- `<contract>_headers()` for response headers;
- `<contract>_response()` only for a complete typed response projection rather than a body dictionary;
- the corresponding exact artifact name for an event, frame, envelope, or other non-response value.

Do not name a response-body builder only after the domain entity, such as `user_profile()`: that reads as a domain factory and hides the oracle artifact. Do not add an `expected_*` prefix either—the callable names the semantic artifact, while separately bound expected values use `expected`/`expected_*`. Repeating `body`, `headers`, or `response` at the call site is useful role information even when the owning module is named `responses.py`, because direct imports erase module context.

A response-oracle builder returns one exact complete test-owned public structure, optionally with explicit field overrides for legitimately shared variants. It never accepts the actual response/result, reads production schemas/DTOs/defaults/constants, queries repositories, arranges state, invokes the application, asserts, or chooses among unrelated contracts through a mode flag. If sibling operations only resemble one another but do not own the same response contract, keep separate local builders instead of coupling their expected truth.

Use module-level functions for ordinary cases. Prefer a pytest `TestClass` when several complete cases can safely reuse materially expensive identical composition/preparation. A fixture performs arrange and one invocation before each method; the method contains every assertion for its own case. Never split one invocation's response/storage observations across methods, share mutable case state, rely on method order, or create a class for one case/cosmetic grouping. Only immutable behavior-independent machinery may use class/session scope. Ordinary support classes such as repositories, Services, Publishers, Collectors, matchers, dataclasses, DTOs, and client wrappers remain unrestricted by this test-class rule.

```python
@pytest.mark.parametrize(
    "make_overrides",
    [
        pytest.param(lambda: {"is_published": False}, id="unpublished"),
        pytest.param(lambda: {"deleted_at": datetime.now(UTC)}, id="deleted"),
    ],
)
class TestUnavailableCharacters:
    @pytest.fixture(scope="class")
    def _prepared_runtime(self, runtime_factory) -> PreparedRuntime:
        return runtime_factory.prepare_read_only_catalog()

    @pytest.fixture
    async def actual_case(
        self,
        _prepared_runtime,
        authorized_api_client,
        character_repository,
        make_overrides,
    ) -> ExclusionCase:
        excluded = await character_repository.create(**make_overrides())
        actual_response = await authorized_api_client.get(PATH)
        return ExclusionCase(excluded=excluded, response=actual_response)

    def test_excluded(self, actual_case: ExclusionCase) -> None:
        assert str(actual_case.excluded.id) not in {
            item["id"] for item in actual_case.response.json()["items"]
        }
```

`ExclusionCase` is a typed preparation context, not an artificial assertion aggregate: it carries the arrange handle and actual invocation result needed by one complete assertion case. If another method checks a different case, it owns its complete assertions and receives an independently executed fixture context.

## Naming and layering

Treat the full node ID as the readable name: directories identify surface and operation, filename identifies category, function identifies the remaining rule, and parameter ID identifies the concrete variant.

Names are derived from the current complete case set, not frozen when the first test is written. After adding or removing cases, read the resulting node IDs bottom-up: each function/parameter names its case, the filename states the narrowest cohesive behavior shared by every case in that module, and the terminal directory still identifies exactly one public operation or independently invokable component. A name that described the original subset but not the expanded set is stale even when every individual test name remains accurate.

Choose these owners before creating files, then recheck them against the final
collected node IDs: surface, public operation, category, remaining case rule,
parameter variant. Do not compensate for an ambiguous directory/category with
a sentence-length function name. Several independent promises joined by
`and`/`or` are a reason to inspect case cohesion, not an automatic naming error;
one complete case may legitimately assert several direct artifacts.

- Primary business contract: `test_contract`.
- Other business rules: short observable verb phrases such as `test_excludes_unavailable` or `test_preserves_order`.
- Access: `test_unauthenticated`, `test_authorized`.
- Errors: `test_not_found`, `test_conflict`, `test_dependency_unavailable`.
- Metrics: `test_emits_request_count`, `test_skips_failed_request`.
- Validation: `test_<field>_accepted` and `test_<field>_rejected`, or the same pair with a relationship name such as `test_date_range_*`.

Do not repeat the endpoint/component, category, HTTP method/path, `success`, `happy_path`, `works`, or Given/When/Then segments. Add qualifiers only to disambiguate contracts in one file.

Outside validation, put the general case first and give it the complete shared public contract. Later edge/variation tests arrange and invoke independently but assert only the fact that changes. This is assertion layering, never execution-order or state coupling.

## Parametrization

Use `pytest.mark.parametrize` for all variations of one contract. Give every row one concise explicit readable name through `pytest.param(..., id=...)` or a complete `ids=[...]` list. Shared constants and composed rows are fine when they preserve explicit readable IDs and independent values. Describe the condition or boundary—not `case-1`, raw data, or an implementation detail.

Parameter rows contain the real values and expected outcomes. Never pass a scenario key and decode it with `match`, `if`/`elif`, or a mapping. Never read the pytest ID to drive behavior.

Stable values may be passed directly. Fresh values use same-signature factories invoked during arrange:

```python
@pytest.mark.parametrize(
    "make_overrides",
    [
        pytest.param(lambda: {"app_id": "another.app"}, id="different-app"),
        pytest.param(lambda: {"is_published": False}, id="unpublished"),
        pytest.param(
            lambda: {"deleted_at": datetime.now(UTC)},
            id="soft-deleted",
        ),
    ],
)
async def test_excludes_unavailable(
    authorized_api_client,
    character_repository,
    make_overrides,
):
    excluded = await character_repository.create(**make_overrides())

    actual_response = await authorized_api_client.get(PATH)

    assert str(excluded.id) not in {
        item["id"] for item in actual_response.json()["items"]
    }
```

Do not mix raw values and factories behind `if callable(...)`. Move a complex factory to the neighboring `payload.py`.

## Validation

Create separate homogeneous parametrized acceptance and rejection functions for each field in `test_validation.py`: `test_<field>_accepted` and `test_<field>_rejected`. Keep unrelated fields valid and vary only the target. Combine fields only when the application defines a relationship between them; use the same accepted/rejected pair with the relationship name. Do not introduce a TestClass merely to group the values of one validation field.

Across the pair for each field include:

1. one randomized ordinary valid value when appropriate;
2. every meaningful valid lower/upper boundary;
3. the nearest representable invalid value immediately outside each boundary;
4. representative invalid shapes/values required by the contract.

The accepted function contains the ordinary valid value and every meaningful valid boundary. The rejected function contains the nearest values immediately outside each boundary plus the remaining invalid shapes/values. For an enumeration or registered discriminator, the accepted function tests every publicly allowed member and the rejected function tests at least one disallowed member instead of using one randomized success. This public member set takes precedence over a broader transport/schema representation: do not invent a successful minimum/maximum string row when routing or dispatch correctly rejects every unregistered value. Keep the nearest invalid representation boundaries only when they remain useful acceptance/rejection evidence.

Each function owns one fixed public outcome. Assert its status/acceptance signal directly rather than passing it through parametrization. Rejection rows may carry the varying exact expected error, but never an acceptance sentinel such as `None`; accepted rows do not carry error parameters. Do not branch on status, error presence, or an outcome/scenario label. When rejected inputs produce genuinely different public status/error contracts, use additional narrowly named rejection-only functions instead of restoring a mixed matrix.

```python
@pytest.mark.parametrize(
    "name_factory",
    [
        pytest.param(
            random_valid_name,
            id="ordinary-valid-value",
        ),
        pytest.param(
            lambda: "aa",
            id="minimum-length",
        ),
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
                "message": AnyStr(length_gt=0),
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
    assert actual_response.json()["error"] == expected_error
```

Validation proves only whether the application accepts or rejects the supplied value. A valid row checks the exact public acceptance signal, not downstream business output/artifacts already protected elsewhere. An invalid row checks the validation error contract. When rejection contractually forbids direct effects and the implementation path could reach them before rejection, add one focused rejection-safety case that proves the relevant artifact is absent; do not repeat that artifact assertion in every invalid parameter row. Matchers are allowed only on the expected side for dynamic error leaves; keep the tested field, exact boundary result, location, error code, and contractual message literal whenever fixed.

When a valid row would trigger unrelated expensive work, a performance double may suppress that work only under the conditions above. It must not replace the validator or any code responsible for acceptance/rejection.

## Operation coverage and layout

For [external characterization](configuration.md#external-targets), use the
versioned public inventory and flag inaccessible registration evidence.
Inventory depth follows the task: the relevant selected surface for focused
work, the complete registered/reachable surface for full coverage review.
Include mounted, hidden-from-schema, feature-gated, operational, job, scheduler,
worker, and message-handler candidates. Inspect final framework registrations,
not just decorators or test directories: confirmation/rendering GET and mutating
POST, mounted method handlers, and synthesized admin/framework actions remain
separate functional `method + path` identities even within one UI flow.

Apply [Coverage registry](configuration.md#coverage-registry) in full to classify
mandatory product APIs/background operations, selected internal operator SSR
workflows, and non-contract exclusions. It canonically defines SSR
`standard`/`focused`/`exclude`, documentation-only exclusion, new generalized
class decisions, and the mandatory-scope conflict gate. A valid SSR choice is
not itself a conflict; it never exempts a separate product API or registered
background operation.

Build the transient matrix through [reconciliation.md](reconciliation.md),
including applicable generalized rule/depth, terminal owner, primary node,
categories, and authoritative outcomes. Census and scenario completeness are
separate: operation/`test_contract` presence never proves all outcome classes.
For each outcome, follow the protocol's forward/reverse, dimensions, complete
promise, source-candidate, and authority rules. Do not copy operations into
configuration or maintain a persistent path/operation registry.

A `focused` generalized rule still inventories its complete matching surface
before applying its agreed selection. Selected SSR workflows get every
applicable action and promised outcome at full depth; other focused classes
retain their agreed aspects/depth. Report the exact selected boundary and
excluded workflows, never silent convenient samples or unqualified full
product coverage.

For ordinary product endpoints, identity is `HTTP method + path template`. For JSON-RPC endpoints, identity is `HTTP method + JSON-RPC method`; the shared transport path is not the endpoint identity. For WebSockets, the route handshake/lifecycle is one identity and each client command is `route + subprotocol when contractual + message discriminator`. Operational health/liveness/readiness probes are excluded from the product-contract mapping and governed by the exception below.

Under the standard layout, map every contract-bearing product operation one-to-one to a terminal directory:

```text
POST /api/v1/auth/token       -> test_api_v1/test_auth/test_issue_token/
GET  /api/v1/users/{user_id} -> test_api_v1/test_users/test_get_user/
POST + JSON-RPC users.create -> test_jsonrpc/test_users/test_create_user/
WS /api/v1/chat              -> test_api_v1/test_chat/test_chat_websocket/
WS /api/v1/chat + chat.send  -> test_api_v1/test_chat/test_send_chat_message/
```

The two WebSocket operation kinds therefore use different primary category files:

```text
test_chat/
├── test_chat_websocket/       # route handshake and lifecycle
│   ├── test_connection.py     # accepted connection, close, resource release
│   ├── test_access.py         # when the handshake is protected
│   └── test_errors.py         # application-owned connection failures
└── test_send_chat_message/    # independently invokable command
    ├── test_business_logic.py
    ├── test_validation.py
    └── test_errors.py
```

Use this hierarchy:

```text
tests/
└── test_api_v1/                 # mandatory public surface
    ├── client.py
    ├── conftest.py
    ├── errors.py
    └── test_auth/               # optional one-level organization
        └── test_issue_token/    # mandatory terminal operation
            ├── conftest.py
            ├── errors.py
            ├── payload.py
            ├── test_access.py
            ├── test_errors.py
            ├── test_validation.py
            ├── test_business_logic.py  # only for actual business behavior
            └── test_metrics.py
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

An API/JSON-RPC qualifier distinguishes version, visibility, or logically
unrelated API surfaces, for example `test_api_v1`, `test_api_admin`, or
`test_jsonrpc_internal`. Use nonempty lowercase alphanumeric snake-case
segments, with no doubled/trailing underscores. Do not invent first-level
aliases for test type (`test_functional`), direction (`test_ingress`,
`test_delivery`), transport (`test_http`), or an internal layer
(`test_maintenance`). Use the actual public invocation boundary, not the
side effect, implementation module, or dependency being called. An incoming
handler that emits HTTP requests still belongs to `test_consumers`; a job that
publishes messages still belongs to `test_jobs`. Distinct public invocations
remain independently owned even when they share one implementation. Do not duplicate a job as a CLI case solely because a command launches it.

The optional middle level names a real domain area; the terminal level names
one public operation/component. Neither has a fixed name list. Categories
remain files inside the terminal level, not replacement operation directories.
Do not classify a child directory solely from its spelling: `test_errors` can
name an actual product resource, but cannot stand in for all error cases of
unrelated operations. Reconcile these roles from entrypoint and collected-node
evidence through [reconciliation.md](reconciliation.md#layout-role-pass), not
just from path depth or the `test_` prefix. If an entrypoint does not fit the
supported families, request a policy decision rather than silently inventing
a family or mislabeling the operation.

Each level must distinguish real consumers or behavior. Do not add an umbrella
directory solely to repeat that every test is functional/integration/black-box,
or fill the optional organization level when it adds no domain distinction.
Categories such as errors, validation, or metrics do not become terminal
operations merely because that aspect contains several cases. The category
name follows from the operation's contract; a class/module in production is
not itself the operation identity.

The hierarchy and common category meanings are an adaptive default, not a reason to mass-move a mature coherent suite. With `layout = "preserve"`, retain an established unambiguous vocabulary. Category filename aliases are not separately configurable: a behavior-specific filename follows from the public contract aspect rather than a user-maintained name map. A broad unrelated layout refactor requires explicit authorization; renaming or splitting a touched category/component whose expanded case set made its old name false is ordinary local conformance work.

Choose every category filename by the public behavior it groups. The primary contract is not automatically business logic and belongs in the category that accurately names what it proves:

- business rules, domain outcomes, state transitions, retry, and business/config variants in `test_business_logic.py`, including validly shaped requests rejected by domain state such as insufficient balance;
- an explicitly promised idempotency/replay contract in `test_idempotency.py`;
- unauthenticated rejection and authorized access in `test_access.py` when protected;
- every public input in `test_validation.py`;
- application-owned transport, dependency, operational, and non-domain failures in `test_errors.py`;
- emitted/suppressed metrics in `test_metrics.py` when present;
- another cohesive public contract aspect in a concise `test_<behavior>.py`, such as `test_connection.py` for a WebSocket route or `test_registration.py` for an explicitly selected registration contract.

Use one category for a cohesive family of cases, not a separate filename per case, parameter, or outcome. Before finishing any scope expansion, compare the filename with the full resulting case list. If new cases broaden one still-cohesive behavior, rename the module to the narrowest truthful shared aspect; if they introduce a second independently cohesive aspect, split the module. For example, a file initially named for replay becomes stale when it also owns live delivery, retention, scoping, and fan-out; choose a truthful delivery-level category or split only when those aspects have genuinely separate contracts. Never keep the historical name merely to minimize the diff or place the new cases in whichever existing file is convenient.

Do not mirror handler branches or stored `kind`/`status` values into files by
default. Distinct actions of one operation remain cases/parameters unless they
form independently cohesive contract aspects. Conversely, recovery, error
reporting, and compatibility do not belong in one module solely because they
all arose from an uncertain result. After splitting by aspect, keep each
function name short enough that the complete node ID supplies its context.

Never use `test_business_logic.py` as a generic primary-success file, and do not create `test_success.py`, `test_happy_path.py`, `test_works.py`, vague `test_behavior.py`/`test_technical.py`, or empty category files. Prefer an established precise term over inventing a synonym. With a preserved mature layout, adapt an already unambiguous equivalent rather than renaming untouched files without explicit authorization. Never substitute another endpoint, smoke test, access case, validation row, workflow, or fixture bootstrap for the operation's own primary contract.

Classify by the meaning of the contract, not merely by the fact that the response is error-shaped. A domain rejection belongs with the rule that produces it; an infrastructure/dependency/protocol failure belongs with errors. Preserve a mature layout whose ownership is already coherent instead of starting a mass rename solely to adopt this vocabulary.

Under the standard layout, non-API product groups use the same surface/optional-area/terminal-component rule. Never create `test_infrastructure/` or `test_application/`: infrastructure and application startup are suite prerequisites, not separately tested behavior.

Map every registered job, scheduled task, and incoming-message handler contract one-to-one to its own terminal component (or its coherent preserved-layout equivalent) and primary contract test. Identify a job/task by its invocation contract and a handler by its incoming message contract plus public handler/route identity. Shared processes, schedulers, queues, exchanges, topics, transports, or production modules do not merge independently invokable handler contracts:

```text
catalog_deletion job       -> test_jobs/test_catalog_deletion/
hourly economy settlement -> test_schedulers/test_economy_settlement/
media.deleted consumer    -> test_consumers/test_media_deleted/
```

Give each such component its own applicable errors, business rules, artifacts, configuration, metrics, and regressions. Use validation coverage when the public input contract has application-owned validation. Do not count another job/consumer, a workflow, fixture bootstrap, or a shared runner smoke test as coverage.

Separate shared worker/runtime behavior from handler contracts. Cross-cutting dispatch, envelope rejection, acknowledgement/requeue/dead-letter policy, and unknown-message behavior belong to one dedicated worker/runtime component only when that behavior is itself selected for coverage. Each handler component tests only handler-specific input, application-owned errors/business rules, and direct artifacts; it does not repeat generic runtime cases. Conversely, a shared worker/runtime behavior contract never substitutes for a handler's own `test_contract`. If runtime behavior is not in the public contract, observe only the handler's public outcome unless the user explicitly opts into additional focused coverage.

Do not create `test_topology.py`, a topology component, or topology cases under another name. Exchange/topic/queue/subscription identity and type, bindings/routing, dead-letter arguments, durability/auto-delete, QoS/prefetch, and consumer/handler registration belong to the mandatory messaging bootstrap described in [infrastructure.md](infrastructure.md). They do not receive contract-matrix rows, TestClass cases, parametrization, or runtime coverage-registry decisions. Settlement policy remains a separately selectable behavior contract.

For a registered handler, derive its outcome matrix from public input and every application-owned branch with a distinct observable result in a contractually reachable or explicitly tolerated state. Include acknowledged no-op/missing target, stale or mismatched accepted state, prerequisite absence, preservation/rejection, lock ownership outcome, and date/TTL boundary only when they change settlement or direct artifacts. Do not manufacture corrupt state, assert internal calls/locks/queries, or mirror private branches that collapse to an already-covered public result.

For external schedulers use supported registration/inspection evidence; report inaccessible guarantees, never infer scheduling from a successful job run. For every in-process registered scheduler, prove the actual framework registration: observe the callback and trigger registered through the supported scheduler composition/inspection boundary. Manually calling a wrapper plus comparing a separately maintained schedule DTO does not protect `add_job(...)`, callback wiring, or trigger configuration. Keep this deterministic; do not start a live clock-driven scheduler merely to invoke the callback manually, because a background tick creates a second-invocation race.

When worker settlement is selected, every terminal policy needs a positive deterministic artifact. Success must prove acknowledgement/settlement (or equivalent non-redelivery state); an empty rejected/dead-letter queue alone is insufficient because an unacknowledged in-flight delivery produces the same absence. Expose the smallest typed test-owned projection supported by the broker/runtime boundary and keep raw delivery objects private.

Health endpoints are the narrow opt-in operational exception. Cover them only when the coverage registry selects them. Under the standard layout put them directly under `tests/test_health/` as focused files such as `test_liveness.py` and `test_readiness.py`; do not add terminal operation directories or category files. These checks do not receive the product black-box contract matrix. Start the real composed application, invoke each probe through the configured target transport, and assert only the probe's status/body and application-owned readiness classification. Do not use health checks to test PostgreSQL, Redis, RabbitMQ, S3, migrations, fixture bootstrap, retries, failure recovery, or dependency reliability.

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

Use exact literals and native operators whenever possible. Use `OrderedList` when order is contractual and matcher composition/diagnostics materially help; otherwise an ordinary list is clearer. Use `UnorderedList` only when order is not contractual. It preserves exact length and duplicate multiplicity and performs one-to-one matching; never implement it with sets, heterogeneous sorting, or greedy broad matches. Do not introduce matcher classes for plain length, membership, or exclusion checks that read more directly as `len`, `in`/`not in`, `all`, or a comprehension.

For object/DTO actual values, use a test-owned object matcher such as `Object(...)` when dynamic fields prevent exact construction. It compares the object as one value, checks the advertised test-owned/public type constraint when one is intentionally supplied, and compares an explicit exact attribute set with nested literals/matchers. Partial attribute matching uses an explicitly partial type such as `PartialObject(...)`, not a boolean mode on the exact matcher, and is allowed only for an intentionally extensible public contract whose declared subset is complete or for a focused variation/edge case whose remaining stable attributes are already protected by the primary exact contract. The matcher never constructs, validates, serializes, or decodes through a production DTO/schema.

## Failure signaling

Use normal assertions for predicates and structures. Use `pytest.raises` only when the public boundary itself is exception-based. HTTP responses, WebSocket handshake denials, frames, close events, rejected messages, and other protocol outcomes remain values even when a third-party client initially represents them as exceptions; normalize those documented outcomes in the test-owned adapter. Use `pytest.fail("reason")` only when control flow reaches an explicitly forbidden branch that cannot be expressed clearly with a direct assertion.

Never manually raise `AssertionError`/generic exceptions merely to fail a test. Never catch an unexpected application/support exception and replace it with `pytest.fail`; let the original traceback propagate. Test-support cleanup may catch and re-raise unchanged with bare `raise` after cleanup.
