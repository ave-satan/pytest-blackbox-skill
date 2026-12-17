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

Private application storage rules require [direct state access](configuration.md#external-targets). With public access on either target, use the smallest necessary public prerequisite operations through domain clients. Keep their results distinct from the tested invocation; fail setup on an unexpected prerequisite result. Inspect effects through public reads, not a repository coupled to the target's private schema. Do not infer persistence from an echoed response.

Use test repositories for case-level state with storage semantics: database rows, cache entries, stored objects, search documents, and equivalent addressable resources that can naturally be created, queried, updated, or deleted.

Tests perform all arrange and artifact inspection against such sources through public function-scoped repository fixtures. They never request raw database connections, Redis clients, S3 clients, search clients, or private repository dependencies.

Repository classes are ordinary allowed support classes under `tests/repositories/`; they are not pytest test classes. For external direct access, fixtures use the [external transaction lifecycle](infrastructure.md#migrations-and-database-transactions) instead of all shared rollback and application binding instructions below. In ordinary in-process cases, public fixtures constructing them live in `tests/fixtures/` and depend on the relevant private isolated client or on the database stack's function-scoped rollback boundary. For SQLAlchemy this is the exact `Connection`/`AsyncConnection` yielded by `_database_transaction`. Explicit concurrency cases use only the separately named committed-state repository adapters described later in this section and composed according to [fixtures.md](fixtures.md) and [infrastructure.md](infrastructure.md).

When the project uses SQLAlchemy, do not import or use `Session`, `AsyncSession`, `sessionmaker`, or `async_sessionmaker` anywhere in test functions or test support. Database repositories execute SQLAlchemy statement objects through `Connection.execute` or `AsyncConnection.execute`, matching the project's concurrency model: `select()`, `insert()`, `update()`, and `delete()`. Do not use ORM unit-of-work methods such as `add`, `add_all`, `flush`, `refresh`, relationship mutation, or session query APIs. The production application may keep its own ORM session internally; ordinary test composition passes only the outer connection through a production-owned binding hook, while the explicit concurrency composition follows the committed-connection carve-out below. For another database stack, use its supported low-level statement/query and transaction API with the same repository-only test boundary; do not imitate SQLAlchemy types or introduce an unsupported production seam merely to match this example.

Repositories manipulate case data only. They do not provision/drop databases, buckets, namespaces, or indexes; do not run migrations; do not send the HTTP request/job/message under test; and do not contain assertions.

Do not model transports, queues, topics, streams, deliveries, or emitted messages as repositories. Use domain Publishers and Collectors from `tests/messaging/`.

## Repository interfaces

Group by the state being mutated or observed: model/table, aggregate root, cache namespace, object resource type, or another coherent ownership boundary. This does not mandate a repository per table: one domain repository may own several tables when they implement one coherent resource or aggregate. A catch-all `Storage` combining unrelated domain state obscures ownership and result/cardinality contracts; split or narrow it by the actual operations and consumers, not by mechanically renaming it or adding empty repository layers. A helper belongs to the repository that owns its target state; never place it in a neighboring repository merely because that repository can discover a foreign key or identifier. Implement only operations tests need, using canonical names:

- `create(**overrides)`;
- optional `create_many(amount, **overrides)`;
- `get_one(**filters)`;
- `get_one_or_none(**filters)`;
- `get_many(**filters)`;
- `count(**filters)`;
- `exists(**filters)` for one clearly defined resource/state;
- `update(target, **changes)`;
- `delete(target)`;
- explicit `update_many`/`delete_many` only for a real reusable bulk case.

Do not add generic aliases such as `get`, `find`, `fetch`, `list`, or `remove`. `get_one` requires exactly one match; `get_one_or_none` returns `None` only for zero and rejects multiplicity; `get_many` returns a concrete collection; `count` returns an integer; `exists` returns a boolean.

For an ordinary single-resource repository, read/cardinality methods share optional keyword-only exact-match filters. No filters means the complete already-isolated case scope. Add a domain-named query only when a join, predicate, ordering, projection, or relationship cannot be expressed clearly with exact filters. Never rely on incidental store order.

Specialized CRUD methods follow the public support naming rule in [fixtures.md](fixtures.md#public-support-api-naming). The repository class/fixture already names the default domain noun, so start with the canonical shortest operation: `SessionRepository.create()`, not `create_session()`; `MediaRepository.get_many()`, not `get_media_assets()`. Add only the smallest target, role, state, outcome, or cardinality qualifier needed to distinguish sibling capabilities: `create_avatar`, `get_gallery_photos`, `mark_deleting`, or `delete_expired`. Keep the base canonical method public even when semantic constructors exist. The name must agree with the returned or mutated entity and cardinality. An owner/context argument does not replace a different target name: a media repository method returning a character is not `create_character(character)`. A persisted discriminator such as `source="catalog"` does not justify `create_catalog` unless “catalog” is itself the stable domain role exposed to tests. Keep the same domain vocabulary across aggregate and lower-level repositories; implementation details such as joins, storage backend, batch strategy, or “last asset” stay private.

`create(**overrides)` generates only the minimally valid default resource: every required field/relationship receives a fresh in-constraint generated value; optional fields remain absent so model/store defaults apply; explicit genuinely case-specific overrides apply last. Review this against the actual table/resource contract—requiredness, nullability, defaults, keys, and body constraints—not against what an existing fixture happens to provide. For object/file repositories, ordinary `create()` generates a minimal valid key/body itself; tests supply them only when their value is the case.

Factor minimal value construction into one private builder used by both write paths. `create` builds one value set and performs one insert. `create_many` calls the builder once per item so values remain fresh, then performs one real bulk insert and returns the complete typed collection; it never calls `create` in a loop. For a multi-store aggregate, preserve the same principle wherever the involved APIs support bulk semantics: a domain bulk constructor delegates to lower-level bulk methods and must not conceal repeated single-record writes.

Recognized domain kinds/roles/statuses/states use semantic constructors:

```python
await media_asset_repository.create_avatar()
await user_repository.create_admin()
await order_repository.create_pending()
```

Do not write raw discriminator calls such as `create(media_type="avatar")` or `create(status="pending")` in tests. Each semantic method delegates to `create`, calculates fresh execution-time defaults, and applies defining fields last so `**overrides` cannot contradict its name. Repeated setup of the same recognized kind/status combination is evidence of a missing semantic constructor, including on aggregates; name its coherent domain state rather than every possible field combination or the calling test. Keep canonical CRUD available and add only capabilities the cases need. Use base `create(...)` explicitly for an intentionally nonstandard/contradictory edge state.

Apply the same owner-relative rule across CRUD: prefer `get_one`, `get_many`, `count`, `update`, and `delete` when the repository has one unambiguous owned resource. A qualifier belongs only to a genuinely different target/state/outcome, not to the repository noun repeated for readability. A method that returns raw Redis members, object keys, database references, hashes, or index entries is not a domain query merely because its name contains a user/resource noun: return a typed domain value through `get_one`/`get_many`/`count` or remove the capability when tests do not need a contractual observation.

`update` and `delete` target one explicit model/resource or stable identifier. Bulk variants accept explicit filters and return the affected count.

In ordinary in-process cases, database repositories use the same transaction-owned rollback boundary as the application and never independently commit, roll back, begin another transaction, open a separate client/connection, or escape the transaction. With SQLAlchemy, use the same `Connection`/`AsyncConnection` and build statements against mapped tables. Return explicit immutable DTOs/records for multi-column domain results and scalars for counts, existence checks, identifiers, and primitive projections—never generic database row mappings or session-bound ORM instances. Return a mapping only when that mapping is itself the explicit stored domain value, such as JSON/JSONB metadata. This example is SQLAlchemy-specific:

```python
class UserRepository:
    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def create(self, **overrides: object) -> UserRecord:
        values = minimal_user_values() | overrides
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

When—and only when—`test_concurrency = true` and an authoritative race contract is under test, expose separately named concurrency repository fixtures backed by a private connection factory. Each arrange mutation runs in and commits its own short transaction; each artifact read uses a fresh transaction so independently committed application results are visible. The repository still exposes typed domain CRUD rather than connections/transactions, and the owning fixture deletes all committed case artifacts deterministically. Never give raw connection factories to tests, reuse this adapter in ordinary cases, or make ordinary repository `create` commit.

## Aggregate repositories

When one coherent state requires coordinated work across several tables or stores, create a narrowly named aggregate/domain repository. Do not copy multi-repository setup into tests, force it into an unrelated model repository, or create a generic `TestRepository`/`DataRepository`.

Treat one arrange/inspection operation requiring multiple repositories in the test as a missing capability. The aggregate fixture owns private clients/connections/lower-level repositories; the test receives only the aggregate public fixture for that operation. A test may still use several repositories for genuinely independent entities or observations.

Aggregate `create(**overrides)` builds the minimally valid coherent aggregate across its stores. It may generate object bodies/keys, persist objects, propagate returned metadata into database rows, and return one stable domain object. Specialized constructors delegate to this base path.

Accept already-known owner/resource records or stable handles when extending a prepared context. Reuse their identity rather than regenerating the baseline actor, rediscovering it through storage, or asking tests to repeat a cross-repository construction sequence. Review aggregate constructors against their callers and returned typed value: canonical creation plus semantic variants must describe the same owned aggregate, while independent entities/observations need not be forced into one repository.

Do not expose one broad aggregate `exists()` when it collapses independently meaningful states. Provide one method per domain observation:

```python
class MediaAssetRepository:
    def __init__(self, connection, objects) -> None:
        self._media = MediaRepository(connection)
        self._objects = objects

    async def create(self, **overrides: object) -> Media:
        original = await self._objects.create(body=generators.binary())
        preview = await self._objects.create(body=generators.binary())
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
        return await self._objects.exists(media.storage_key)

    async def preview_exists(self, media: Media) -> bool:
        return await self._objects.exists(media.preview_storage_key)
```

Name observations in domain/resource terms, not hidden backend terms such as `s3_exists` or `database_exists`. Separate methods make partial deletion/leakage visible instead of redefining `exists` to mean “any constituent remains”.

Assert those independent observations directly. Do not return `(False, False)` and do not synthesize a mapping/dataclass solely to collapse assertions:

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

Natural independent observations receive direct assertions. A separately bound checked observation uses `actual`/`actual_*`; arrange-only entities keep domain names. An already compound artifact receives one comparison: exact when closed, or a partial structural matcher only for an intentionally extensible natural container with a complete application-owned subset or a variation/edge case whose remaining elements are already protected. Never rebind independent observations to generic `result` or manufacture a combined object only to merge database, cache, object, status, or body assertions.

Functions defined inside test modules may perform only pure in-memory construction/transformation. If a helper creates, reads, updates, deletes, or correlates external state—or accepts fixtures/repositories to do so—move it to the narrowest repository method. Reusable payload building belongs in `payload.py`.

Reusable helpers and support APIs return named typed objects for structured internal results. Use immutable dataclasses or focused DTOs for created entities, credentials, prepared contexts, object metadata, collected messages, and any result with multiple semantically named fields. Do not make callers remember string keys in `dict[str, object]` or positions in tuples. A dictionary remains appropriate only when the dictionary itself is the public/natural value: JSON or message payload, headers, configuration overrides, arbitrary metadata, or an intentionally raw stored mapping. Convert multi-column database result mappings to DTOs before returning them from repositories.

Preserve and reuse known preparation data. A repository or fixture that creates an entity returns the complete typed record required by downstream setup, including stable storage identifiers needed to address related state. Client/worker/consumer fixtures, state repositories, and public entity fixtures reuse that record rather than issuing `get_one`, `select`, index scans, Redis reads, or equivalent lookups merely to recover known setup data. Pass the known identifier into the repository that owns the next mutation; do not make another repository rediscover it and then mutate foreign state. Re-read when a later setup step or the tested application operation may have changed persisted state, or when the current persisted state is itself the artifact. Disposable intermediates that no consumer needs do not have to be returned.

## Generated data

Do not keep case-specific payloads, messages, rows, or object bodies as ready-made JSON/YAML/CSV/binary cases. Generate them during arrange through one project-owned facade and ordinary builders.

For a new suite, use `tests.generators/` as the single public facade. Select the backend during onboarding; Faker is the default, not the public interface contract. Keep backend initialization and providers in private domain modules and export only stable domain generator functions/objects. Tests and payload builders never import Faker/provider classes directly. Preserve a coherent existing facade in a mature suite instead of renaming it mechanically.

Choose a random effective seed for every ordinary run, initialize the backend before generated values are used, and report the seed in test-session output so a failed run can be reproduced. Accept an explicit CLI seed override. Under the same effective seed, providers remain deterministic and produce values inside domain/model constraints. Parallel workers may derive stable worker sub-seeds, but environment resource uniqueness also includes a run/worker identifier and never relies on generated data alone.

When a file itself is the public contract, create a file-contract builder that produces successful, boundary, and invalid variants. The builder may use checked-in real files as templates, but tests do not substitute a directory of ready-made cases for an explicit matrix. Return bytes/file-like values when natural; let a fixture own any temporary filesystem lifecycle.

## Payload builders

Generated-data access and functions that build in-memory request/message data are never fixtures. Put component-specific payload/data functions in a neighboring `payload.py` and import them directly. This does not prohibit lifecycle-bound fixtures from returning persisted entities through the typed preparation context described in the fixture reference:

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

Matcher constructor validation compares only constraints the caller supplied. Never substitute finite numeric/string-length sentinels for an unbounded side: domains may exceed an arbitrary machine-width assumption, and a valid matcher such as `AnyInt(gt=2**63)` must remain constructible. Validate each present bound directly, then validate only present lower/upper pairs against each other.

`Object(...)` (or one consistently named equivalent exposed by `tests.cmp`) compares an object/DTO as one natural value. By default it requires exactly the advertised public attributes and recursively compares their values with literals or nested matchers. Allow an optional exact type constraint only when the output type itself is public and contractual; using that type for `isinstance`-style matching does not permit constructing expected values, applying production defaults/validation, or reusing production serialization. Partial attribute matching must use a separately and explicitly named public matcher such as `PartialObject(...)`, never `Object(partial=True)`. The same naming rule applies to mappings: exact mappings are ordinary dictionaries and a partial matcher is named by its semantics, for example `PartialMapping(...)`, rather than configured with a boolean strictness switch. Partial matching remains limited to an intentionally extensible public object/container whose declared subset is complete or a focused variation/edge case whose remaining stable attributes are already protected by the primary exact contract; it never silently ignores unknown stable fields in a closed primary contract.

`UnorderedList` preserves exact length and duplicate multiplicity with correct one-to-one matching. Use an ordinary list for exact ordered values. `OrderedList` is appropriate when order is contractual and matcher composition or diagnostics materially help; do not wrap every compound item in a partial matcher merely to check one ordered field. Project that field with a list comprehension and compare ordinary lists when the ordered scalar projection is the focused property and complete item contracts are protected elsewhere. Use `UnorderedList` only when order is genuinely not contractual. Prefer `assert len(actual) == expected`, membership predicates, and comprehensions to dedicated `ListLength`, exclusion, or similar matchers that add no semantics.

## Time-dependent artifacts

Distinguish time used to **arrange state**, time **produced by the operation**,
and time that **decides the outcome**.

- If the case needs only a state such as overdue, expired, or older than
  another record, express it through the owning repository or input builder
  (for example, `await reminder_repository.create_overdue()`). Compute fresh
  relative dates during arrange; fixed historical inputs are fine if they
  stay valid for the case. Avoid repeated incidental date arithmetic, and
  do not call another application operation to age or prepare records.
- If the date, ordering threshold, or calendar boundary is what the case
  distinguishes, keep the decisive input values, timezone when relevant,
  and expected outcomes visible in the test or its parameter rows. Helpers
  may encode those inputs, not choose or hide the values under test.
- Check the precision, interval, or order promised by a generated timestamp
  where that promise is covered. Do not repeat the same timing assertions in
  unrelated variations; preserve required fields and constraints in the
  primary comparison.

Never replace the application's or storage's real clock with a frozen,
patched, simulated, or manually advanced clock. A supported injection seam
does not make the substitute real or observationally neutral. For timestamps
generated during invocation, capture a real interval around the public
operation, then retrieve the artifact through its repository:

```python
started_at = datetime.now(UTC)

actual_response = await api_client.post(PATH, json=user_payload())

finished_at = datetime.now(UTC)
actual_created = await user_repository.get_one()
assert started_at <= actual_created.created_at <= finished_at
```

Capture the lower bound during arrange as close as practical to invocation and the upper bound immediately after completion, before slow inspection. Use timezone-aware values, normalize database precision only when contractual, and compare interval/order rather than exact `now()`. Do not hide the artifact read in a test-local helper.

Trace the asserted value to its actual source, including transaction-stable
database time. If the contract derives a deadline from an input or a confirmed
external timestamp, compare against that value and the independently specified
rule, not an invocation interval. A supported public date/period/as-of input
is valid case data, not a way to replace the application clock or to supply
evidence for unrelated timestamps or TTLs.

If a wall-clock branch (for example, the last allowed minute of a working
window) cannot be selected through a supported boundary, changing the age of
a record is not a substitute. Report the exact blocked cases. Do not wait
for the right time of day, make tests depend on when CI runs, or add a test-only
`now=` input. With separate explicit approval, a focused check **outside the
black-box suite** may exercise a pure calendar policy with explicit date/time
inputs. Check the policy's use and effects separately through the real
application wherever deterministic evidence is available. The policy check
does not prove that the worker applies the rule or close a blocked black-box
case; there is no configuration exemption or permission to fake clocks.

Apply real-time bounds to expirations and TTLs measured from the operation.
For a configured duration `ttl`, an expiry based on the time of invocation
normally satisfies:

```python
assert started_at + ttl <= created.expires_at <= finished_at + ttl
```

For a storage TTL, capture `started_at` immediately before invocation, read the TTL through its repository immediately after deterministic completion, and then capture `observed_at`. Derive the lower bound from the real elapsed interval and the documented storage precision/rounding; the upper bound is the configured TTL. For example, with a one-second-resolution integer TTL, allow only the one-second quantization implied by that API, not an arbitrary safety margin:

```python
actual_ttl = await token_repository.get_ttl(token.id)
observed_at = datetime.now(UTC)

elapsed_seconds = (observed_at - started_at).total_seconds()
elapsed_bound = (
    math.ceil(elapsed_seconds / storage_resolution) * storage_resolution
)
expected_min_ttl = configured_ttl - elapsed_bound
assert expected_min_ttl <= actual_ttl <= configured_ttl
```

Keep configured duration and storage resolution explicit and independently sourced from the public contract/test environment. Do not copy a production TTL constant into the expectation, freeze time, sleep, retry, poll with delays, or add unexplained slack such as `expected_ttl - 2`. If the store exposes an absolute expiry artifact, prefer checking that value because it avoids read-time TTL quantization.
