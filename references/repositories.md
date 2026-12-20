# Repositories, generated data, matchers, and time

## Contents

- [Repository boundary](#repository-boundary)
- [Repository interfaces](#repository-interfaces)
- [Aggregate repositories](#aggregate-repositories)
- [Artifact inspection](#artifact-inspection)
- [Generated data](#generated-data)
- [Payload builders](#payload-builders)
- [Compound-value matchers](#compound-value-matchers)
- [Time-dependent artifacts](#time-dependent-artifacts)

## Repository boundary

With public access on either target, including concurrency cases, use only supported public domain capabilities, never test repositories. Minimize prerequisite operations, fail setup on unexpected results and separate them from the tested invocation. Inspect via public reads; echoes do not prove persistence. Public messages and exported objects may be contractual; vendor SDK access alone never makes private state public. Report unavailable prerequisites rather than switching modes.

Only with [direct access](configuration.md#external-targets), arrange and inspect addressable state (rows, cache entries, objects, search documents) exclusively via public function-scoped repository fixtures in `tests/fixtures/`. Keep classes in `tests/repositories/`, clients and dependencies private. Repositories handle case data, not provisioning, migrations, assertions or application calls. For transports and messages use Publishers and Collectors in `tests/messaging/`.

- External direct: follow the [external transaction lifecycle](infrastructure.md#migrations-and-database-transactions) instead of shared rollback or app binding.
- Ordinary in-process: use isolated clients or the application's function-scoped rollback boundary. Never open separate connections/transactions, commit or roll back independently. For SQLAlchemy pass the exact `Connection`/`AsyncConnection` from `_database_transaction` through a production-owned binding hook; only production may use ORM sessions.
- In-process races: see [Repository interfaces](#repository-interfaces) for the committed adapter exception.

SQLAlchemy tests and support never use `Session`, `AsyncSession`, their factories, ORM queries or unit-of-work operations. Execute mapped-table statements (`select`, `insert`, `update`, `delete`) through the sync/async connection's `execute`. Other stacks use supported low-level query and transaction APIs without imitating SQLAlchemy or inventing production seams.

## Repository interfaces

Group operations by owned state (resource, namespace, aggregate), not necessarily per table. Split unrelated catch-all storage by consumers and capabilities; avoid empty layers. A helper belongs with its target, not a neighbor that can discover its ID.

Implement only needed canonical methods, without generic aliases like `get`, `list` or `remove`:

- `create(**overrides)`, optionally `create_many(amount, **overrides)`.
- `get_one(**filters)` requires exactly one match; `get_one_or_none(**filters)` allows zero as `None`, never multiple. `get_many(**filters)` returns a concrete collection, `count(**filters)` an integer and `exists(**filters)` a boolean for one defined resource/state.
- `update(target, **changes)` and `delete(target)` take one explicit resource or stable ID. Reserve `update_many`/`delete_many` for reusable bulk cases with explicit filters and affected counts.

For an ordinary single-resource repository, read/cardinality methods share optional keyword-only exact-match filters. No filters means the complete already-isolated case scope. Add a domain-named query only when a join, predicate, ordering, projection, or relationship cannot be expressed clearly with exact filters. Never rely on incidental store order.

Follow [owner-relative naming](fixtures.md#public-support-api-naming): `SessionRepository.create()`, not `create_session()`. Qualify only a distinct target, role, state, outcome or cardinality (`create_avatar`, `delete_expired`). Match the actual entity and cardinality, not an owner argument, backend, join or incidental discriminator. Keep domain terms consistent across layers.

- Check `create` against actual keys, nullability, defaults and body constraints. Generate fresh minimally valid required fields/relationships (including object key/body); omit optional fields and apply case-specific overrides last.
- Share a private values builder. Build once per item; use one insert for `create`, one bulk insert returning all typed records for `create_many`. Delegate to lower bulk APIs across stores where supported; never disguise loops over single writes as bulk.
- For recognized kinds, roles and states use semantic constructors like `create_admin()` or `create_pending()` instead of raw discriminator overrides. Delegate to public `create`, generating fresh defaults at execution and applying defining fields last. Repeated coherent combinations warrant constructors even on aggregates; avoid per-test permutations. Use base `create` explicitly for contradictory edge states.

For example, `create_avatar(**overrides)` should call the base constructor with the role applied last. A stored `source="catalog"` alone does not justify `create_catalog`; the name must denote a role tests actually use. Keep the same canonical method available to intentionally arrange inconsistent data when the contract requires tolerance.

Expose only contractual domain observations, not incidental storage keys, hashes or index entries. Return immutable DTOs for multi-column results, scalars for primitive projections, IDs, counts and existence, mappings only for actual domain mappings. Never expose database rows or session-bound entities. SQLAlchemy example:

```python
class UserRepository:
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def create(self, **overrides: object) -> UserRecord:
        values = _minimal_user_values() | overrides
        result = await self._connection.execute(
            insert(User.__table__).values(**values).returning(*User.__table__.c)
        )
        return UserRecord(**result.mappings().one())

    async def get_one(self, **filters: object) -> UserRecord:
        statement = select(User.__table__)
        for field, value in filters.items():
            statement = statement.where(User.__table__.c[field] == value)
        result = await self._connection.execute(statement)
        return UserRecord(**result.mappings().one())
```

Only for an authoritative in-process race with direct access and `test_concurrency = true`, provide separately named typed concurrency repositories via a private connection factory. Commit each arrange mutation in its own short transaction and read each artifact in a fresh transaction. The fixture deterministically deletes all committed case artifacts. Never expose factories or use these adapters for ordinary cases.

## Aggregate repositories

One operation spanning repositories needs a focused domain repository. Its fixture owns private clients and lower repositories; tests request only the aggregate for that operation. Keep independent entities or observations separate.

Build the minimal coherent aggregate via `create(**overrides)`; semantic variants delegate and return the same typed domain entity. Extend known owners/resources by record or handle, without recreating or rediscovering them. Propagate returned storage metadata. Expose independent observations separately so partial deletion stays visible:

```python
class MediaAssetRepository:
    def __init__(self, connection, objects) -> None:
        self._media = MediaRepository(connection)
        self._objects = objects

    async def create(self, **overrides: object) -> Media:
        original = await self._objects.create()
        preview = await self._objects.create()
        return await self._media.create(
            storage_key=original.key,
            preview_storage_key=preview.key,
            **overrides,
        )

    async def create_avatar(self, **overrides: object) -> Media:
        return await self.create(**(overrides | {"media_type": "avatar"}))

    async def media_exists(self, media: Media) -> bool:
        return await self._media.exists(id=media.id)

    async def original_exists(self, media: Media) -> bool:
        return await self._objects.exists(key=media.storage_key)

    async def preview_exists(self, media: Media) -> bool:
        return await self._objects.exists(key=media.preview_storage_key)
```

Use domain names, not backend names. Assert directly without bundling independent observations into tuples, mappings or DTOs:

```python
async def test_deletes_media(media_asset_repository, worker_client):
    media = await media_asset_repository.create_avatar()

    await worker_client.process(media.id)

    assert await media_asset_repository.media_exists(media) is False
    assert await media_asset_repository.original_exists(media) is False
    assert await media_asset_repository.preview_exists(media) is False
```

## Artifact inspection

Start every test from no mutable application state left by another test. Inspect newly produced database artifacts without filters by default:

- `get_one()` proves exactly one artifact;
- exact `get_many()` collection comparison proves content and cardinality;
- `count()` proves cardinality when content is not the contract;
- `count() == 0` proves absence when no stable target is available;
- a focused `exists(...)` proves one clearly identified resource/state.

Do not query by an ID returned by the operation merely to hide unexpected extras. Add filters only when the case explicitly arranged unrelated records or tests selection/isolation behavior. Do not redundantly assert both count and complete collection equality.

Use domain names for arrange data and `actual`/`actual_*` for bound observations. Assert independent results directly; compare each natural compound artifact once under [matcher rules](#compound-value-matchers).

Test-module helpers are pure in-memory transformations/builders only. Move external state access or correlation to its owning repository; reusable payloads go in `payload.py`.

Return immutable named records for structured support results (credentials, prepared contexts, object metadata, messages), never positional tuples or internal dictionaries. Keep natural mappings such as JSON, headers, overrides or metadata.

Return complete typed setup records with downstream identifiers. Reuse them across client, worker, consumer, repository and entity fixtures; pass known IDs to the next mutation's owner. Re-read only for potentially changed or independently observed state. Omit unused intermediates.

## Generated data

Generate case data during arrange, not from ready-made JSON/YAML/CSV/binary cases. Use one project facade (`tests.generators` for new suites; preserve coherent existing names). Choose the backend at onboarding (default `generators_backend = "faker"`). Initialize privately before use; expose stable domain generators, never direct provider imports in tests/builders.

Randomize and print the effective session seed, supporting explicit CLI override. Ensure reproducible, in-constraint values; stable worker sub-seeds are optional. Environment uniqueness independently requires run/worker IDs.

For file contracts build success, boundary and invalid variants, optionally from real checked-in templates. Return bytes/streams where natural. Fixtures own temporary files.

## Payload builders

Import component-local in-memory builders from neighboring `payload.py`. Neither generators nor builders are fixtures:

```python
def user_payload(**overrides: object) -> dict[str, object]:
    values = {
        "name": generators.user_name(),
        "email": generators.email(),
    }
    return values | overrides
```

Repositories own persisted state; payload builders own in-memory request/message mapping values; fixtures own lifecycle and injected capabilities. Do not replace a natural JSON/message dictionary with a DTO merely to satisfy the typed-helper rule.

## Compound-value matchers

When the natural actual value is an object, dictionary, list, or nested structure, start with native Python equality. Use exact dictionaries and lists for known structures; add `tests.cmp` leaves for dynamic scalar constraints or a structural matcher only for semantics native equality cannot express clearly:

```python
assert actual_response.json() == {
    "id": AnyStr(),
    "name": AnyStr(length=10),
    "retry_count": AnyInt(lte=3),
    "steps": [{"name": "created", "position": 1}],
    "tags": UnorderedList(["featured", AnyStr(length_gt=2)]),
}

assert actual_created == Object(
    id=AnyUUID(),
    status="ready",
    score=AnyInt(gte=0),
)
```

Matcher classes are ordinary allowed support classes, never fixtures or pytest test classes. Keep one public `tests.cmp` import surface and private implementation modules. Matchers implement pure exact-type-aware `__eq__`, useful constraints, constructor validation, immutability, and informative `repr`; they contain no fixtures, generators, clocks, I/O, or application access.

Validate supplied bounds individually and in present pairs. No finite sentinel for unbounded sides: `AnyInt(gt=2**63)` must work.

- `Object` (or consistent equivalent) recursively matches exactly the public attributes. Constrain type only for contractual public types, never to construct expectations or reuse production defaults, validation or serialization.
- Pass the entire observed value to separately named `PartialObject` or `PartialMapping` equivalents, never strictness flags. Cover the complete owned subset of an intentionally extensible container, or a focused variation whose remaining stable fields have primary exact coverage. Closed primary contracts require exact comparison.
- `UnorderedList` requires noncontractual order, exact length and one-to-one matching preserving duplicates. Prefer plain lists for ordered values; use `OrderedList` only for useful composition or diagnostics. If only scalar order matters and item contracts are covered elsewhere, compare a comprehension to a list. Prefer native length and membership checks to redundant matchers.

## Time-dependent artifacts

- Arrange incidental age via repository/input builders such as `create_overdue()`, using fresh relative dates or reliably valid fixed history. Never invoke another operation to age records.
- Show decisive thresholds, timezone and outcomes in tests or parameter rows. Helpers encode, not choose, these inputs.
- Check promised precision, interval or order where relevant, retaining primary constraints without duplicating unrelated timing assertions.

Never freeze, patch, simulate or advance application/storage clocks, even via injection. Example for an invocation-generated timestamp (direct access, status-only response):

```python
payload = user_payload()
started_at = datetime.now(UTC)

actual_response = await api_client.post(PATH, json=payload)

finished_at = datetime.now(UTC)
assert actual_response.status_code == 204
actual_created = await user_repository.get_one()
assert started_at <= actual_created.created_at <= finished_at
```

Bracket the operation tightly with timezone-aware bounds before inspection. Normalize only contractual precision; avoid exact `now()`. Trace timestamp provenance, including transaction-stable database time. For derived deadlines use the independent rule and actual input or confirmed external timestamp. Public date/period/as-of inputs cannot prove unrelated TTLs or substitute for clocks.

Report exact wall-clock branches unreachable through supported inputs. Record age cannot select a working window. Never wait for CI timing or add test-only `now=`. Separate explicit approval allows a pure calendar check with explicit inputs **outside the black-box suite**. It neither proves worker integration nor closes the blocked case. Check real application effects separately wherever deterministic; no clock exemption applies.

For expiry relative to invocation, use the same tight before/after bounds around the tested operation. A configured duration is not the time at which a later read observes the artifact:

```python
assert started_at + ttl <= actual_created.expires_at <= finished_at + ttl
```

Prefer absolute expiry. Otherwise capture `started_at` immediately before invocation, read storage TTL through its repository immediately after deterministic completion, then capture observation time. Derive bounds from elapsed time and documented rounding. Example for whole-second duration with remaining seconds rounded down:

```python
actual_ttl = await token_repository.get_ttl(token.id)
observed_at = datetime.now(UTC)

elapsed_seconds = (observed_at - started_at).total_seconds()
elapsed_bound = (
    math.ceil(elapsed_seconds / storage_resolution) * storage_resolution
)
expected_min_ttl = configured_ttl - elapsed_bound
assert actual_ttl >= 0
assert expected_min_ttl <= actual_ttl <= configured_ttl
```

Source configured duration and resolution explicitly from the contract/test environment, never production constants. No sleeps, retries, delayed polling or arbitrary slack. A missing or non-expiring key is not a valid TTL even if a long-running case would make its numeric sentinel fall inside a computed interval.
