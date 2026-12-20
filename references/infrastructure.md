# Infrastructure, messaging, and external systems

## Contents

- [Reliability boundary](#reliability-boundary)
- [Environment lifecycle](#environment-lifecycle)
- [Migrations and database transactions](#migrations-and-database-transactions)
- [Redis and object storage](#redis-and-object-storage)
- [Broker topology bootstrap](#broker-topology-bootstrap)
- [Publishers and collectors](#publishers-and-collectors)
- [External HTTP Services](#external-http-services)
- [No sleeping, retries, or wall-clock waits](#no-sleeping-retries-or-wall-clock-waits)

## Reliability boundary

In-process targets own internal setup; [external deployments](configuration.md#external-targets) own theirs. External HTTP Services below model outbound dependencies, never the target.

Use real local dependencies. Prefer the cheapest supported configuration (including ephemeral resources) preserving application-visible semantics. Never patch application code, bypass artifact-producing adapters, alter production declarations or weaken checks. See [performance doubles](contracts.md#performance-doubles) for the narrow composition exception.

Let startup, configuration, migration, production topology bootstrap and connectivity failures fail setup. No standalone infrastructure, SDK, topology or generic startup/smoke tests (`test_infrastructure/`, `test_application/`). Exclude dependency durability, replication, quorum, HA, failover, backup/restore, capacity, load, restart persistence, generic ordering and filesystem guarantees. Only [operational probes](contracts.md#operation-coverage-and-layout) may check application-owned readiness classification.

## Environment lifecycle

For startup, reuse, reset and parallel preparation decisions, apply [suite performance](performance.md).

Invoke in-process CLIs programmatically. For external command contracts wrap the real executable or documented container invocation privately behind a typed capability: fixed executable, explicit argv, isolated cwd/environment, no shell interpolation, guaranteed cleanup. Preserve nonzero results, stdout and stderr separately from launch errors. No arbitrary commands or implicit Compose. Worker launch alone never proves completion.

Reuse expensive stateless bootstrap per session/worker. For external targets prefer an existing isolated deployment with fresh case tenants/namespaces or deterministic reset of an exclusive sandbox. Before rebuilding per test, identify leaks and compare startup, setup, reset and total cost. Verify isolation via public reads or lifecycle guarantees, including partial setup, repeated/reordered runs, parallel workers and delayed effects; avoid redundant probes. Delete only owned data. Fail visibly and quarantine on reset failure; block without safe isolation.

Choose provisioning privately at onboarding:

- Default `infrastructure = "existing-services"`: protocol-compatible instances. Embedded/project providers or explicit `infrastructure = "testcontainers"` must preserve application-visible semantics.
- Default `compose_lifecycle = "disabled"`. Mature projects may explicitly retain existing Compose management via `compose_lifecycle = "enabled"`. Internal and [external](#external-http-services) Testcontainers choices are independent and use library/Docker APIs, not Compose. No service managers or ad-hoc scripts.

Use Python administration APIs to isolate each in-process database, broker vhost with credentials/permissions, bucket, Redis database/prefix and equivalent resources. Include run and applicable worker IDs, not generated values/seeds alone. Derive configuration automatically without separate manual settings.

In-process bootstrap order:

1. Connect to service administration APIs, provision isolated resources and build immutable session settings.
2. Apply all migrations, then every real production topology bootstrap.
3. Prepare test-owned observers and shared storage/cache primitives.
4. Derive case settings/state and start the function-scoped application.

Teardown reverses ownership safely in `yield`/`finally`: stop applications/background tasks, close clients/connections, reverse every migration, empty resources, then delete database, vhost, bucket, namespace, credentials, queues, keys, objects, and every created resource. A downgrade failure must remain a visible suite error while teardown still attempts resource removal; preserve both failures if cleanup also fails. Partial setup failures must still clean completed steps.

Keep reusable implementation in focused `tests/environment/database.py`, `migrations.py`, `redis.py`, `broker.py`, `storage.py`, and `settings.py`; keep fixture orchestration in `tests/fixtures/`.

Prefer library APIs. Explicit Compose management permits only its lifecycle CLI. Outside this and public commands, require opt-in and a confirmed API gap before using subprocesses. Wrap lifecycle commands in `tests/environment/`: explicit arguments, no shell pipelines, checked status, typed result, guaranteed cleanup. Report limitations. Never bypass programmatic migrations.

## Migrations and database transactions

For external targets do not run the in-process lifecycle below. With direct
access use function-scoped repository adapters with short transactions on
isolated test resources. Commit setup before dispatch; inspect in a fresh
transaction after deterministic completion. A local rollback cannot undo
external writes. Stop producers/consumers before resetting owned state,
including on failure; quarantine dirty resources. Committed visibility across
processes is not concurrency opt-in. Public access permits no private case
queries. In-process public mode keeps fixture-owned bootstrap and rollback,
without exposing private stores to arrange or assertions.

The owning in-process session fixture applies every migration before startup and **must reverse the full configured stack before database deletion**. Use framework APIs (e.g. Alembic `command.upgrade(config, "head")` and `command.downgrade(config, "base")`). Surface downgrade failures while attempting cleanup. Report irreversible migrations or missing safe reversal as incompatible; no silent skip or CLI fallback.

The exact reverse operation depends on the migration stack. Alembic is illustrative, not required. Run the lifecycle once from the database owner; the function-scoped application must not reapply migrations or reverse them after each case.

Only lifecycle success/failure matters. Exclude standalone migration tests; never relocate their checks to bootstrap. No seeding old revisions, asserting preservation or comparing pre/post data, transformations or portability.

Runtime legacy support needs an authoritative product/operational promise, not merely an implementation branch. Arrange in the migrated environment through permitted domain repositories or file/data builders. Invoke publicly; assert only outcomes and direct artifacts, never schema layout, raw keys or conversion algorithms. Report scope limits if migration transfer is necessary.

After migrations, keep mutable application tables empty except explicitly permitted immutable migration-owned reference data.

Define one explicit private function-scoped rollback boundary using the selected database stack's supported transaction/composition API. For SQLAlchemy, use `Connection` or `AsyncConnection` according to the project's concurrency model; the asynchronous shape is:

```python
@pytest_asyncio.fixture(scope="function", loop_scope="session")
async def _database_transaction(_database_connection):
    transaction = await _database_connection.begin()
    try:
        yield _database_connection
    finally:
        await transaction.rollback()
```

Bind every ordinary database-using app, client, job/consumer and repository to this exact private rollback fixture. Never expose it to tests. SQLAlchemy support passes only the connection through a production-owned hook binding normal application sessions to the outer transaction. Tests/support use [connection statements only](repositories.md#repository-boundary), never sessions, factories, unit-of-work operations or separate transactions. Other stacks use equivalent low-level APIs. If unsupported, request authorization for a general production seam, never a test-only hook.

Use an opt-in fixture/marker for paths that may roll back or invalidate the application transaction. Nest a savepoint inside the outer transaction, keeping production sessions and repositories bound and the outer boundary usable for inspection and teardown. No test manipulation or universal savepoints; verify both binding paths when adapting the hook.

Only authoritative races with `test_concurrency = true` use isolated committed state and independently committing production-composed participants. No sequential simulation or shared outer transaction. Fixtures clean committed artifacts deterministically; test repositories still require direct access. Otherwise restore by rollback. No default shared-table truncation or order dependence.

## Redis and object storage

Use real isolated Redis/cache and S3-compatible resources. Only direct access permits repository fixtures; never expose raw clients. Prefer function-scoped prefixes, delete case keys/objects in teardown and enclosing namespaces/buckets at session end.

Treat Redis Pub/Sub/Streams as messaging, not cache repositories.

## Broker topology bootstrap

One private session autouse fixture runs every required production topology bootstrap against an isolated namespace with immutable session settings. Propagate setup failures unchanged. If declaration starts a runtime, await deterministic startup in the empty namespace and close it before yielding. Separate incompatible topologies by suite environment/run.

Broker-dependent applications, workers, Publishers, Collectors and DeliverySources depend on completed bootstrap. Allow only test observation resources afterward. Never copy or assert declarations, bindings, permissions, QoS or handler maps; no topology tests, expected DTOs or per-case redeclarations.

No topology downgrade. Stop owned runtimes, close clients and delete the isolated namespace or individual owned resources. Surface cleanup failures without inverse production declarations, state comparisons or unregister tests.

## Publishers and collectors

Handler components publish public inputs and check handler-specific results. Only for agreed public worker coverage, test shared dispatch, unknown messages and acknowledgement/requeue/dead-letter behavior once in a separate runtime component.

Name [domain adapters](fixtures.md#public-support-api-naming) in `tests/messaging/` by channel/domain and role, never as repositories. Hide protocol, routes, headers and serialization.

- A Publisher sends one builder-generated input through the real route via `publish` or distinct commands like `publish_created`.
- A Collector binds a test-owned observation queue/subscription before production and returns emitted messages.
- A private DeliverySource retrieves one unacknowledged input only for worker boundaries accepting deliveries.

A Collector exposes immediate `collect_one()` and `collect_many()` with no timeout/quiet-period parameters and no assertions. `collect_one` enforces exactly one decoded message and raises a clear adapter multiplicity error for zero/many. `collect_many` drains with the broker's no-wait API until empty. Tests compare returned natural message values directly; use `UnorderedList` only when order is not contractual.

Keep the messaging test oracle independent. Publishers and Collectors must not import or call production envelope/message models, serializers/deserializers, task/event constants, Publishers/Consumers, handler registries, runtime classes, or topology declaration helpers. Define a strict test-owned wire DTO/schema or exact natural mapping, including contractual literals such as task type, version, headers, and field names. Reject missing and unexpected fields where the contract is exact. This intentional duplication prevents a shared production bug from making both stimulus and oracle agree.

Share only private generic transport mechanics. Inject test-owned codecs and session configuration privately. Expose domain methods, not generic transports, channels, raw deliveries or wire parameters. Return immutable DTOs or exact natural wire mappings, never loose `dict[str, Any]`.

Prefer production run-once/process-one consumption. Only a domain worker harness may receive a DeliverySource's raw delivery; never add retrieval to a Collector or construct internal handlers, registries, sessions or runtimes in the harness.

Share exact-cardinality mechanics privately rather than duplicating them across `collect_one()` and the DeliverySource. After deterministic completion, `collect_one()` drains all immediately available deliveries, settles every delivery consumed for a multiplicity decision, and reports the observed count. `collect_many()` drains and settles the complete immediately available set. Observation deliveries are settled in guaranteed cleanup even when strict decoding fails, while the original decoding traceback propagates. A DeliverySource leaves the delivery unacknowledged only after proving there is exactly one and successfully handing it to the production worker; on multiplicity failure it settles every pulled delivery before raising. Never leave cleanup to a later test.

Before collection, await a deterministic signal from the real pipeline: completion of the invoked operation, real consumer task, acknowledgement observation, or a black-box harness completion primitive. For an API dispatch, first classify what response completion means: it may prove awaited broker acceptance; an explicitly scheduled local task must expose a public queued-task artifact; genuinely later fire-and-forget work needs another supported completion seam. Bind collectors before production can occur. If no deterministic public/composition completion boundary exists, report an observability blocker; do not race immediate reads, inspect private task registries, or compensate with elapsed time.

Private fixtures own broker isolation and guaranteed teardown, including adapter closure and draining/deleting observation resources. Use bootstrapped routes without topology helpers. Prefer exclusive/transient auto-delete observers when semantics permit.

Use publisher confirms only for deterministic no-wait input acceptance before consumption. Check persistence or reliability properties only if explicitly application-owned.

For example, a consumer case needs production routes from session bootstrap, a domain Publisher and a worker capability. A Collector observes emitted artifacts on a separate test queue, never by stealing an input from the worker. When sharing typed transport machinery, keep generic encoders, channels and exchanges private; expose domain commands such as `AdminTasksPublisher.publish_delete` and `AdminTasksCollector.collect_one`.

## External HTTP Services

Replace only outbound network traffic to systems outside the local test environment. Do not patch application modules, classes, functions, production clients, repositories, or clocks.

The onboarding choice controls the backend:

- `external_services = "intercept"` (default) intercepts requests in the test process;
- `external_services = "testcontainers"` starts containerized mock servers through Testcontainers;
- `external_services = "mixed"` uses interception and Testcontainers mock servers for different external integrations in the same suite.

Expose one focused domain Service per external system/protocol under `tests/services/` via public function-scoped fixtures. Keep backend URLs, containers, interception and administration private. Testcontainers neither enables Compose nor replaces real internal state. In mixed mode fix each integration's backend in fixture composition, never by case or a per-Service configuration map.

For external targets confirm reachable mock servers or approved interception at the actual outbound boundary before invoking; block otherwise. Pytest-local interception cannot protect another process. In process match the production network stack (for aiohttp use one private function-scoped `_external_http` with aioresponses).

Name methods for domain outcomes or sequences like `respond_not_found` or `raise_timeout`. Hide URLs, verbs, wire data, headers, exceptions, ordering, repetition and registration.

For per-item results model relevant homogeneous and mixed partitions. Preserve cardinality and duplicates in stimuli and artifacts. Check application mapping, preservation and transaction effects, not SDK reliability. If the selected backend cannot express a response, use a real compatible protocol path or report the gap; never patch clients.

```python
class ProfilesService:
    def __init__(self, responses) -> None:
        self._responses = responses
        self._configured = []

    def respond_with_profile(
        self,
        profile_id: str,
        **overrides: object,
    ) -> dict[str, object]:
        payload = {"name": generators.name()} | overrides | {"id": profile_id}
        self._responses.get(
            f"https://profiles.example/profiles/{profile_id}",
            status=200,
            payload=payload,
        )
        self._configured.append(payload)
        return payload

    def reset(self) -> None:
        self._configured.clear()


@pytest.fixture(scope="function")
def _external_http():
    with aioresponses() as responses:
        try:
            yield responses
        finally:
            responses.clear()


@pytest.fixture(scope="function")
def profiles_service(_external_http):
    service = ProfilesService(_external_http)
    try:
        yield service
    finally:
        service.reset()
```

Every Service/interceptor starts empty. Each Service clears its local response plan/bookkeeping in `finally`; the interceptor clears its complete registry after dependents finish. Responses never leak between tests or Services.

Assert application output/artifacts, not Service internals or production-client calls. Verify outbound request details/count only when application-owned integration behavior makes them contractual.

## No sleeping, retries, or wall-clock waits

No sleeps, delayed callbacks, polling delays, retry backoff or teardown waits anywhere in suite code, including helpers. The ban covers `time.sleep`, `asyncio.sleep`, `anyio.sleep`, `trio.sleep` and inherited nonzero defaults. A runner-level safety deadline may abort a hung run as a failure; elapsed time never proves completion, absence or timeout behavior.

Disable application-configurable outbound retry count, delay, backoff, and jitter by default. A retry-contract test enables exactly the minimum attempts, keeps all delays zero, and queues immediate Service responses.

Set application-configurable I/O timeouts to zero only when the client defines zero as immediate/no-wait. If zero means unlimited or is invalid, use the smallest valid positive value. A timeout-contract Service raises the transport timeout immediately; never wait for wall-clock expiration.

Messaging has the stricter rule: no timeout, `asyncio.wait_for`, polling, retry loop, quiet-period window, or sleep. Await deterministic completion and collect no-wait. The non-messaging minimum-positive-timeout fallback above never applies here. If the library or supported production boundary offers no deterministic completion/genuine no-wait seam, report an observability blocker; do not substitute a small elapsed window.

For a non-messaging eventually consistent artifact with no deterministic completion API, bounded immediate polling without any delay is the last resort. Keep the attempt bound explicit and use `pytest.fail` only when the artifact is still absent after that bound. Prefer improving the fixture/harness to expose completion.
