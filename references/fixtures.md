# Fixtures, application composition, and asyncio

## Contents

- [Ownership and dependency direction](#ownership-and-dependency-direction)
- [Public support API naming](#public-support-api-naming)
- [Conftest and fixture visibility](#conftest-and-fixture-visibility)
- [Configuration](#configuration)
- [Application and API clients](#application-and-api-clients)
- [Worker, job, and consumer composition](#worker-job-and-consumer-composition)
- [Reusable clients and runtimes](#reusable-clients-and-runtimes)
- [One async runtime](#one-async-runtime)
- [Scope and cleanup](#scope-and-cleanup)

## Ownership and dependency direction

Fixtures own pytest scope, ordering, orchestration, and guaranteed `yield`/`finally` cleanup. Ordinary modules implement reusable work:

- `tests/fixtures/`: suite-wide fixtures and construction of public repositories, messaging adapters, and external Services;
- `tests/environment/`: resource provisioning, migrations, bootstrap, inspection, and removal;
- `tests/repositories/`: direct-access case CRUD and artifact inspection only;
- `tests/messaging/`: domain Publishers/Collectors plus private generic broker mechanics and DeliverySources when required by a public worker boundary;
- `tests/services/`: outbound external-network response adapters;
- `tests/cmp/`: equality matchers;
- `tests/generators/` by default: project-owned generated-data facade; Faker is the default replaceable backend;
- neighboring `payload.py`: component-local payload/data builders.

Use these roles for new suites, not one module per class. Preserve coherent mature layouts; no configurable aliases, generic `tests/support/` or unauthorized broad moves. Keep fixtures/tests out of provisioning modules; adapters never provision session resources.

Keep fixture-free clients, runners and protocol helpers with their implementation owner. Only small private helpers and typed contexts specific to one composition may stay beside fixtures, never in `conftest.py`.

Allowed import direction is:

```text
production and third-party code
              ↑
root shared test support
              ↑
functional test group
              ↑
optional organizational group
              ↑
terminal operation/component
```

Imports, fixture dependencies and contract values flow toward broader layers only. Never import narrower components or sibling private implementations. Keep child fixtures in their narrowest owning conftest; they may consume broader private dependencies. Check actual composition arguments: shared mechanisms never hardcode a child's route, discriminator, topology, signing rule, payload or expected literals. For example, a shared signer accepts bytes/key/algorithm; the callback adapter supplies encoding and signed fields.

Root support may import supported public production construction/lifecycle entrypoints, interfaces and composition/configuration types. Use public types only for required arguments/results and actual annotations, never oracle construction or codecs. Direct-access repositories may also import mapped table metadata solely for SQLAlchemy Core, never ORM behavior. No internal handlers, registries, runtimes, application state, production codecs, message models, routing/task constants, Publishers/Consumers or internal topology helpers. Third-party protocol/client types remain allowed.

## Public support API naming

Name domain classes, fixtures and methods by role, actual action, target, state or outcome and truthful cardinality. Keep nouns consistent across layers. Owner arguments do not name returned entities. Hide algorithms, callers, optimizations, protocols, tables and discriminators unless themselves stable domain terms.

Use the shortest unambiguous role verb: repositories create/read/count/update/delete, Publishers publish, Collectors collect, Services prepare dependency outcomes, Clients invoke, workers/runners process, builders construct payloads and generators produce values.

- Use `SessionRepository.create`, `GiftPublisher.publish`, `DeletionWorker.run_once`; avoid repeating owner nouns.
- Qualify distinct siblings minimally (`create_avatar`, `publish_delete`, `publish_reindex`). Identify exactly which Service operation fails: `fail_next_channel_inventory` must not imply a failed membership lookup. A short outcome suffices for one operation.
- Truly generic primitives like `AnyStr` or `WebSocketTransport` need no domain noun, but cannot carry child contracts or defaults.

## Conftest and fixture visibility

Root `tests/conftest.py` defines suite hooks and registers focused fixture plugins only:

```python
pytest_plugins = (
    "tests.fixtures.application",
    "tests.fixtures.database",
    "tests.fixtures.repositories",
    "tests.fixtures.messaging",
    "tests.fixtures.services",
    "tests.fixtures.storage",
)
```

Place local fixtures in the narrowest common directory's `conftest.py`. All conftests are pytest-only: no helpers, constants, classes, builders, providers or runtime/SDK implementations. Fixtures can enter focused factories/context managers and expose typed projections.

For broker suites, `tests/fixtures/messaging.py` owns the [private session autouse bootstrap](infrastructure.md#broker-topology-bootstrap) required by broker-dependent fixtures. Keep administration, real production bootstrap invocation and cleanup under `tests/environment/`. Propagate setup failures unchanged.

Fixture names form a public test API:

- public only when requested directly by a test or `usefixtures`;
- `_`-prefixed when consumed only by fixtures, bootstrap, teardown, ordering, or autouse behavior;
- test functions never request underscore-prefixed fixtures; an underscore-prefixed fixture dependency is private to the fixture/bootstrap graph.

Name the actual returned capability: `chat_websocket_client` for a functional client, `authorized_chat_websocket_client` for its baseline variant, generic names only for generic mechanisms. A callable/context-manager factory is `monitored_app_factory`, not `monitored_app`.

Public capabilities (including clients, runners and prepared jobs) compose machinery and baseline identity without direct repository mutations. Prepare actors, credentials and sessions once in a private typed context. Show exceptional transitions explicitly in arrange, not a client variant. Example with direct access and a status-only denial:

```python
async def test_revoked(
    authorized_chat_websocket_client,
    authorized_session_id,
    session_repository,
):
    await session_repository.revoke(authorized_session_id)

    actual_handshake = await authorized_chat_websocket_client.handshake()

    assert actual_handshake.status_code == 403
```

Expose narrow projections, not bags of runtime, storage and Service fields. Inspect reachable behavior, not labels. Only the [TestClass exception](contracts.md#testclass-exception) permits a case-specific function fixture to show arrange transitions and invoke once per method; all assertions stay in methods.

Fixtures must own lifecycle, ordering, configuration, prepared state or meaningful projections. No aliases or local helpers forwarding private fixtures. Declare ordering with unused private dependencies, not `del`. Clean up via rollback, closure, cancellation plus awaiting, deletion or lifecycle APIs.

## Configuration

For external characterization record the deployed profile and use supported public inputs. Report missing profiles; no client override.

In process derive function settings from recursively immutable session configuration. Deep-copy or rebuild nested mutable structures and verify isolation. Parametrize behavior overrides explicitly. Example for a status-only contract:

```python
@pytest.fixture(scope="session")
def _base_settings() -> Settings:
    return load_test_settings()


@pytest.fixture(scope="function")
def settings(_base_settings, request) -> Settings:
    overrides = getattr(request, "param", {})
    return _base_settings.model_copy(update=overrides, deep=True)


@pytest.mark.parametrize(
    ("settings", "expected_status"),
    [
        pytest.param({"feature_enabled": True}, 200, id="enabled"),
        pytest.param({"feature_enabled": False}, 404, id="disabled"),
    ],
    indirect=["settings"],
)
async def test_applies_feature_setting(api_client, settings, expected_status):
    actual_response = await api_client.get(PATH)

    assert actual_response.status_code == expected_status
```

Request public `settings` explicitly. The private application fixture passes that same copy into production wiring before startup. Parameterize expectations independently; never derive them from production defaults/parsing or mutate base or ambient configuration.

Call generators and payload builders in arrange; in-memory values alone never warrant fixtures.

## Application and API clients

For an [external target](configuration.md#external-targets), bind a private HTTP or WebSocket transport to the verified isolated endpoint instead of constructing the application or binding its database. Reuse typed domain clients for the tested action, public reads and necessary public-mode prerequisites. Keep URLs, authentication and wire mechanics out of test bodies. Preserve status, headers and payload when relevant, including expected errors. Share immutable factories and safe pools, not mutable actor sessions. Bound network I/O; do not retry the tested request.

Give application lifecycle, surface HTTP mechanics, and pytest composition one owner each. In a new standard-layout suite use:

- `tests/fixtures/application.py` (in-process only): generic application construction, production-owned infrastructure composition, and lifespan; no HTTP transport or authorization details;
- `tests/test_<surface>/client.py`: transport, client/wrapper types, base URL, headers/cookies/tokens, open/close functions; no pytest fixtures, DB setup, dependency overrides, or lifespan;
- `tests/test_<surface>/conftest.py`: fixture declarations and dependency composition only.

Use `...Transport` for generic protocol mechanics accepting explicit child inputs, `...Connection` for accepted live sessions and `...Client` for domain operations. Compose in ordinary client modules, not conftest. Preserve equivalent mature separation with `layout = "preserve"`. Apply [performance double limits](contracts.md#performance-doubles) even in fixtures.

Trace reachable methods, properties and projections. Domain clients/runners expose only permitted operations and artifact reads. Keep SDKs, messaging mechanics, runtime, routing, codecs and topology private, including dataclass fields. Never call another support object's private members. Add the smallest public capability or move coordinated work to its aggregate owner; don't shuttle raw storage references between APIs.

In-process HTTP surface example. The surface owns the HTTP client. For functional adapters keep operation-specific defaults at their narrowest owner. A synthetic base URL is transport configuration, not permission to open a socket.

```python
# tests/fixtures/application.py
@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def _application(settings, _database_transaction, _redis_isolation):
    application = create_app(
        settings=settings,
        database_connection=_database_transaction,
    )
    async with application.router.lifespan_context(application):
        yield application


# tests/test_api_v1/client.py
@asynccontextmanager
async def open_api_client(application):
    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        yield client


# tests/test_api_v1/conftest.py
@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def api_client(_application):
    async with open_api_client(_application) as client:
        yield client
```

Use distinct unauthorized and authorized instances sharing the in-process application and transaction. Apply real credentials in a separate authorized factory, never by mutating the anonymous client or mocking authorization. With direct access prepare identity/session/token/cookie privately through repositories, not registration/login.

The example's `database_connection` represents a supported production hook binding the [ordinary outer rollback transaction](infrastructure.md#migrations-and-database-transactions). SQLAlchemy support passes only the connection and uses Core; sessions and factories stay in production. Other stacks use equivalent low-level APIs. If missing, request separate authorization for a general production seam, never a test-only provider.

Only enabled authoritative races use independent committing participants via private fixtures. Provide separately named committed repositories **only with direct access**. Public access never permits test repositories, including concurrent cases. Never expose database machinery.

In-process HTTP/WebSocket transports use synthetic addresses, no servers, ports or localhost. Hide ASGI queues/tasks behind generic transport accepting explicit protocol and route inputs. Return expected handshake denial as a typed value, not an empty context under `pytest.raises`. Live-session adapters may raise on unexpected denial.

Race each in-process event/frame wait against application/runner task completion. Propagate original task failures; cancel and await only losing internal waits, never mask missing completion with timeouts.

## Worker, job, and consumer composition

For external execution invoke the deployed command, scheduler, job or broker route through a domain runner or Publisher. Require a supported completion signal and no competing consumer. Do not recreate the handler graph, drive internal entrypoints or assume an in-process delivery hook. See [environment lifecycle](infrastructure.md#environment-lifecycle) for CLI safeguards.

In process invoke a production-owned composition API analogous to `create_app` with public configuration, case resources and ordinary outer rollback binding. Production constructs handlers, registry, sessions, broker adapters and runtime. Use its public process-one/handle/run-once capability. Never inspect application state, obtain session factories, recreate dispatch mappings or instantiate internals.

Publish one independently encoded message via the real broker route. Prefer production consumption; if the boundary takes a delivery, a private DeliverySource hands it over unacknowledged. Expose only domain methods to tests.

If missing, report the blocker and request separate authorization for a general boundary used by the real entrypoint. No test-only paths.

## Reusable clients and runtimes

When optimizing fixture lifetimes or shared setup, apply [suite performance](performance.md).

Share immutable or stateless bootstrap at session scope: factories, signers, base settings, safe pools and administration clients. Share prepared instances only if unable to retain case state. Bind thin function-scoped facades to current transactions, settings and namespaces; reset mutable surfaces in teardown. Isolate entire actors/runtimes when mutated, under lifecycle test or configured incompatibly.

Keep persisted identities, sessions, credentials, cookies, headers, mutable clients/workers, jobs, observers and messages function-scoped. Prepare baseline once via repositories with direct access; public mode allows minimal necessary public prerequisites like login (never login to test login).

Reuse all needed setup records and stable handles via private immutable typed contexts. Omit unused intermediates. Example for direct access:

```python
@dataclass(frozen=True, slots=True)
class AuthorizedContext:
    user: UserRecord
    session_id: UUID
    credentials: Credentials


@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def _authorized_context(
    user_repository,
    session_repository,
) -> AuthorizedContext:
    user = await user_repository.create()
    authorization = await session_repository.create_authorization(user)
    return AuthorizedContext(
        user=user,
        session_id=authorization.session_id,
        credentials=authorization.credentials,
    )


@pytest.fixture(scope="function")
def authorized_user(_authorized_context: AuthorizedContext) -> UserRecord:
    return _authorized_context.user


@pytest.fixture(scope="function")
def authorized_session_id(_authorized_context: AuthorizedContext) -> UUID:
    return _authorized_context.session_id
```

Project cached values into clients, workers and other consumers. Re-read only potentially changed state or observed artifacts. Use named typed fields for internal results, never positional tuples, string-key bags or synthetic assertion aggregates. Natural mappings like JSON, headers and overrides remain dictionaries.

The same context can supply `_authorized_context.credentials` to an independent authorized-client factory. Tests requesting both an actor and a client must receive the identity used to authenticate, without extra queries. Keep this baseline distinct from a case-specific transition such as revocation.

## One async runtime

The loop invariant applies to the pytest process, including all imported support it executes. A genuinely separate process (e.g. a relay) owns its own loop. Verify the launch boundary; a filename or main guard does not authorize driving a loop from pytest.

For an asyncio project using pytest-asyncio, use exactly one pytest-managed event loop from session setup through session teardown:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
asyncio_default_test_loop_scope = "session"
```

Every explicitly configured async fixture uses `loop_scope="session"`, regardless of its cache scope. Create, use, and close engines, connections, clients, tasks, futures, locks, queues, transports, lifespan, and environment resources on that loop. Production-owned ORM sessions remain inside application code on this same loop.

Under that pytest-asyncio model, never call `asyncio.run`, `asyncio.Runner`, `asyncio.new_event_loop`, `asyncio.set_event_loop`, or `run_until_complete`; never define another event-loop fixture. Convert synchronous fixtures that bridge to async work into async fixtures and `await` setup/teardown.

For AnyIO, Trio, or another supported async test backend, use one coherently owned suite runtime/backend and its native fixture lifecycle; do not add or mix asyncio loops to imitate the example. Do not force an event loop or async fixtures onto a fully synchronous project. Match the application's concurrency model end to end.

## Scope and cleanup

Use session scope for the single async loop when applicable, immutable base configuration, service-administration connections, isolated logical-resource lifecycle, migrated schema, and expensive stateless/immutable application, client, transport, signer, and runner factories.

Use function scope for derived settings, database transactions, repositories, persisted actors and credentials, generated records, prepared jobs, queue bindings/collectors, Redis/S3 case namespaces, external network interceptors/Services, and every application/client/worker/consumer/runtime layer that captures or mutates those values. Split stable session factories/bootstrap from this thin case binding instead of rebuilding the whole stack.

Trace effective resource → owner → setup/use/cleanup and runtime through fixture graphs, factories and context managers. Keep review evidence transient. A session factory provisioning databases per call still violates [session lifecycle](infrastructure.md#environment-lifecycle); do not promote mutable apps to compensate.

Use guaranteed `yield`/`finally` cleanup. Reserve autouse for universal requirements in scope. Fixtures never assert test outcomes. Only a [TestClass case fixture](contracts.md#testclass-exception) may perform the tested invocation: arrange and invoke once per method at function scope, returning the result for complete assertions in that method. Share only immutable expensive class composition, never case data, transactions, credentials, responses or artifacts.
