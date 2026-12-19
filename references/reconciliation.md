# Semantic reconciliation

Use this protocol for contract-test work. It makes semantic claims explicit
without creating a persistent per-operation registry.

## Applicability and structural preservation

For new/changed behavior or expected truth, test writing, semantic repair, or a
coverage/completeness review/audit, read and apply **every section below** within
the selected scope. Conditional examples/dimensions apply when their contract
exists; mark non-applicability explicitly, not by silently skipping a pass.

A full test-suite or component refactor to this policy requires full scoped
reconciliation, even from green. Preserve existing valid evidence and verify
before/after correspondence alongside the [scenario gate](#scenario-gate).

A green, purely behavior-preserving structural repair (or review of that diff)
uses this narrower path instead. Record its objective and green baseline, then
verify before/after correspondence of collected cases/parameter rows and every
assertion, including complete primary values, boundaries, and multiplicity.
Verify the same public invocation/boundary; truthful surface/operation/category
and case names through the [Layout-role pass](#layout-role-pass); and preserved
support dependency direction, privacy, fixture/resource ownership, and lifecycle
through the applicable canonical references. Run focused collection/execution
and scoped deterministic/semantic checks as specified in [tooling.md](tooling.md).
Review emitted semantic items for the preserved/changed responsibilities and
report what is outside this limited verification. No artificial red is needed.

This path does **not** require re-proving whole-component authority/coverage or
an unrelated scenario/counterfactual census. It permits no new or changed
behavior, oracle, arranged state, or application composition semantics. If any
of those changes, switch to full scoped reconciliation for the affected
promises, including [Scoped contract drift](#scoped-contract-drift) across their
complete owning component; do not broaden into unrelated components.

Never ignore a discovered unsupported/contradictory old expectation. Report it
as a separate pre-existing issue, with authority/status when known, and obtain
direction if resolving it exceeds the repair. Structural success establishes
preservation and the named corrections only, not complete coverage or broad
policy conformance. The repair workflow never authorizes production writes.

## Requirements-first starting point

For new/changed behavior or specification-only test work, begin with the
[business-case catalog](contracts.md#requirements-first-business-cases) before
using implementation branches as scenario candidates. Map the cases into the
transient matrix and their owning business/dedicated categories. Inventory
validation, access, technical errors, and other contract aspects separately;
they do not stand in for required domain outcomes. A business rejection is
classified by its domain rule, not its error-shaped response.

When no implementation exists, use specified operation identities and planned
test nodes rather than pretend to have registered/collected evidence. Reconcile
them against real registrations and collected nodes as those become available.
Keep the catalog and matrix current through implementation: a newly clarified
promise gets an authoritative row and test before its behavior changes. Source
presence alone never justifies a new promise or broader task scope.

## Authority boundary

Reconcile setup and observation against the effective [state access](configuration.md#external-targets), not the transport name. A public broker input may arrange a public-mode RPC case; it is not evidence that the consumer itself is covered.

For [external characterization](configuration.md#external-targets), use the
versioned public inventory in place of unavailable registrations. State any
inventory limitation; do not infer full coverage from reachable examples.
Keep observed-only baselines separate from normative rows: a reproducible
observation may have a labeled snapshot case, but unresolved expected truth
remains ambiguous and unsupported normative assertions remain unsourced.
Neither a snapshot nor an accepted risk closes a contract gap. Do not require
private source access for this target; report unavailable evidence explicitly.

Expected truth comes from authoritative product requirements, accepted design
decisions, and independently owned public protocol definitions. A final
framework registration proves that an operation exists, but not what every
scenario should do. Application source reveals candidate states, branches, and
artifacts; it never promotes its current behavior to expected truth. Existing
tests are evidence to reconcile, not requirements.

Distinguish a required outcome from a tolerated failure or risk. A requirement
that permits an adverse outcome does not require the test to reproduce it:
counterfactually, a safer implementation must not fail a contract test solely
because that adverse outcome disappeared. Test the guaranteed boundary and
classify any source-only behavior as unresolved rather than turning it into an
oracle.

When no authoritative source resolves an observable source branch, mark it
`ambiguous` and request a product decision. When an existing test has no
authoritative contract, mark it `unsourced`; do not preserve it merely because
production still contains the exercised branch.

## Scope conflict gate

Before assigning coverage status, compare the operation census with
requirements, accepted project exclusions, and `[tool.pytest-blackbox.coverage]`.
The registry may narrow non-contract surfaces and internal operator-facing
SSR views/forms; the explicit concurrency choice is separate. Inventory every
matching SSR action before applying `focused`, then put selected business
workflows into the evidence matrix and list unselected workflows separately as
out of scope. Neither registration nor functional HTML form submission alone
makes a valid SSR scope choice conflict with this policy. If an exclusion also
reaches a mandatory product API, registered job/scheduler/handler, or selected
SSR workflow, report the exact conflict and ask for an authoritative decision.
Do not count an excluded operation as `covered`, override the project decision,
or weaken the mandatory boundary on your own. Continue independent in-scope
work, but withhold a complete claim for the disputed surface.

## Transient evidence matrix

Build the matrix before editing, update it as authoritative cases emerge, and
reconcile it again after the final case set is known. Keep it in working notes
or the task report, not project configuration.
Each row records:

- stable operation/component identity;
- precise authoritative requirement reference, or an explicit unresolved/absent
  marker for `ambiguous`/`unsourced` evidence;
- initial state and relevant actor/owner identity;
- one tested public stimulus (or the shortest authorized sequence);
- expected public response, event, settlement, or other direct observation;
- expected created/changed artifacts;
- explicitly promised absent or unchanged artifacts;
- actual collected pytest node ID including parameter ID where applicable,
  or an explicit evidence gap (a planned ID is never collection evidence);
- reconciliation status.

Keep evidence types distinct: a collected regression case, a one-off script,
a live acceptance observation, and a fixture prerequisite prove different
things. A manual calendar or protocol probe does not replace a collected case
for that contract. Record exactly which verification boundary a user narrowed;
limiting live acceptance does not silently remove otherwise in-scope
authoritative contracts from the automated matrix. Keep this evidence transient.

The row's `covered` status is a claim about the whole promise, not a shorthand
for a green node. For each independently breakable observation, identify the
assertion or direct artifact read in the final collected node that would fail
if only that observation were wrong. Recheck this before closing a changed
scope even when execution and lint pass. A test that merely executes the branch,
checks a reported count, or checks one representative item is `partial` when
other promised items can still be wrong. Keep the proof concise and transient;
do not add a persistent
per-operation registry or one matrix row per implementation branch.

Use exactly these statuses:

- `covered`: one collected case distinguishes every independently breakable
  promise in the row;
- `partial`: a case exists but leaves at least one promised observation,
  artifact, absence, boundary, or identity dimension unprotected;
- `missing`: authoritative behavior has no distinguishing collected case;
- `ambiguous`: observable behavior exists but authoritative expected truth is
  unresolved;
- `unsourced`: an existing test asserts behavior with no authoritative basis.

Do not claim the selected scope complete while any row is `partial`, `missing`,
`ambiguous`, or `unsourced`. Report all five status counts even when some are
zero.

## Scenario gate

Apply to `write`, `develop`, `audit` and full test refactors within the
requested boundary. Never expand a narrow repair, migration or read-only
request. Full operation coverage does not establish scenario coverage.

1. **Before edits**, enumerate all in-scope scenarios from requirements,
   including non-business dimensions. Reconcile available source candidates
   and existing collection into the [matrix](#transient-evidence-matrix).
   For each scenario identify the exact row of a parametrized test or
   individual case and which check would fail for each broken promise.
   Keep missing evidence explicit.
2. **After assembling the cases**, collect, run and verify the selection,
   then search again from scratch. Set aside the matrix, test tree and
   previous findings. Independently derive scenarios from the requirements
   and challenge them against available registrations and source conditions
   (public variations for opaque targets). Only then compare this fresh list
   with the matrix, actual node IDs and distinguishing assertions. Include
   previously omitted scenarios and weak or absent observations.
3. **Repeat without waiting for a prompt.** For every confirmed, feasible,
   authorized gap, add the missing case or strengthen its checks, update the
   matrix, rerun affected verification and repeat step 2. In `develop`, run
   the fresh search on the test set before production changes and again after
   implementation; return to the [test-first gates](contracts.md#contract-first-test-first-workflow)
   before changing any newly implicated behavior. Never encode a bug as truth.
4. Stop when a fresh comparison finds no actionable gaps or progress is
   blocked. In read-only mode compare once and report without edits. Continue
   independent work; never retry an unchanged blocker. For unresolved authority,
   access or observability, give the affected scenario, risk, options and
   recommended decision via [finding resolution](resolution.md). Ask for the
   needed choice without reopening current decisions. If another pass
   makes no progress, report the blocker instead of looping. Blocked rows retain
   their actual status; stopping does not establish completeness.

## Bidirectional reconciliation

Perform both passes. Neither substitutes for the other.

1. **Requirement to test.** Within the agreed coverage boundary, map every
   authoritative operation, scenario, public outcome, boundary, and direct
   artifact to a collected node. List consciously excluded operator-SSR
   workflows outside the five status counts; do not represent them as tested.
2. **Test to requirement.** Map every collected behavior case back to a precise
   authoritative requirement (or explicitly labeled external observation,
   separately from required coverage). A route, source branch, test name, or green
   assertion is not sufficient authority.

The reverse pass must include old tests inside a changed scope. It catches
removed features, disabled behavior, obsolete compatibility promises,
documentation-only routes, accidental aliases, and implementation branches
that outlived their product requirement.

## Layout-role pass

Before creating or moving tests, map each selected public operation to its
surface family using the actual public invocation/registration evidence, then
to an optional domain area, its terminal operation/component, and applicable
category files. Record this mapping beside the transient matrix; do not create
a persistent path registry or project-specific alias map. Under `standard`, use
the vocabulary in [contracts.md](contracts.md); under `preserve`, prove the same
ownership roles in the established coherent vocabulary without imposing a new
tree on untouched code.

After the final case set is known, inspect the collected node IDs and reconcile
bottom-up: cases belong to one cohesive category, each terminal owns one public
operation/component, each optional level adds a domain distinction, and the
first level matches the invoked surface. Different entrypoints do not become
one operation because they share a runner, queue, handler class, or side effect.
Health probes use their explicit flat-layout exception. Check fixture/helper
ownership against these same consumers rather than reproducing the application's
internal layers in test support.

A clean depth/prefix check, canonical-looking directory name, or mechanical
rename from `test_functional` to `test_api` does not prove these roles. Cite the
public entrypoint and representative final node for every affected terminal;
report unresolved ownership as a conformance blocker and ask for the missing
decision rather than claiming the layout conforms. Keep coverage status separate:
a well-named missing case is still missing, and a fully covered operation can
still have a layout violation. For a scoped workflow, inspect the affected
terminals and shared owners only; do not expand this into a full-suite audit.

## Scenario-dimension pass

Before designing support or writing cases, show a compact applicability
matrix per selected operation alongside the business catalog. Include domain
outcomes, access (each independent credential, role and denial), validation,
technical errors, metrics and direct effects, plus the dimensions below.
Group identical applicability patterns but map each operation to its own
evidence. Mark not applicable with a shared reason where possible. For each
applicable promise identify how to arrange the state, invoke the boundary
and independently observe the result. If one is impossible, identify the
missing prerequisite early, keep the actual coverage status and follow
[finding resolution](resolution.md); do not wait, fake time or invent a seam.
Update this same matrix as requirements evolve. Recheck final collected
nodes against it before closing a block. During review reconstruct it from
evidence; do not infer historical planning. No separate permanent inventory.

For each operation, explicitly mark each dimension below as applicable or not
applicable. Add cases only when the dimension produces an independently
observable contractual difference; never build a Cartesian product merely to
exercise branches.

- actor, owner, tenant, session, application, or namespace isolation;
- entity lifecycle and absent/present/pending/final/stale state;
- compound identity with one member changed;
- time, local date, timezone, deadline, expiry, and TTL boundaries;
- behavior-affecting configuration;
- state captured before an external call and revalidated after it;
- synchronous response, dispatch, worker execution, and later delivery phases;
- batch homogeneity, mixed outcomes, cardinality, and duplicate multiplicity;
- repetition only when an authoritative sequence (including rate limiting) requires it;
- concurrency only when both authoritative and enabled by project policy.

Whenever ownership affects selection or access, answer this question with a
case or an explicit not-applicable reason:

> Can an artifact owned by actor A incorrectly change the result observed by
> actor B for the same resource?

Whenever application state may change while an external dependency is in
flight, distinguish the contractual snapshot from any required post-call
guard. Use a deterministic Service-controlled transition or another supported
composition seam; never use sleep, time freezing, timeout races, or
application-source patching.

Isolate each independently decisive condition. To prove that a recent close
prevents retention deletion, make other age conditions eligible for deletion;
otherwise an old-root filter can mask a missing close-time guard. Apply the
same reasoning to membership, time ordering, identity, and lifecycle guards.
For contractual inclusive time/calendar boundaries, distinguish equality and
the nearest meaningful value on either side at the public resolution. Apply
[Time-dependent artifacts](repositories.md#time-dependent-artifacts) to separate
ordinary dated state from wall-clock decisions and report blocked cases. Cover
each accepted action whose result differs, not merely its unauthorized variant.
An unavailable authority source is a separate outcome from a confirmed denial
when the contract promises fail-closed behavior. Dependency failures with
different application-owned settlement/retry outcomes also remain separate.

For read-before-act guarantees, arrange the relevant fact only in the external
Service/store that the operation must consult. A separate ingress/handler test
does not prove that the acting operation performs that read. Assert the public
decision and its positive/absent artifacts, never that a private method ran.

## Complete-promise pass

A case is complete only when it distinguishes every independently breakable
part of its requirement. Reconcile the natural public response and every direct
artifact separately, including explicitly promised absence or preservation.
Examples include an exact queued message, exact stored-row count, unchanged
balance, absent cache operation, or no emitted task.

For asynchronous work, reconcile both producer and executor for each
contractually distinct task kind in scope. A producer case proves the complete
queued artifact; a separate executor case arranges that artifact directly,
invokes the real public worker boundary once, and proves the resulting update,
publication, or other direct effect. A queued render/update is not evidence that
the target was changed. Do not turn this mapping into a multi-operation user
journey or one terminal directory per implementation discriminator.

Treat generated interaction data as part of the producer's contract: action
target/URL, discriminator, resource binding, version, authentication context,
and signature when contractual. A client helper that fabricates a correct
callback proves only the consumer; it cannot protect malformed published
controls. Assert the complete application-owned producer value independently,
then test the consumer with independently encoded valid/invalid inputs. A
helper must not repair or normalize the actual producer output before assertion.
If the outbound control and the inbound callback use different envelopes,
check each against its own wire contract. Reusing the consumer request builder
as evidence for the producer can hide a mismatch between the two.

Observe an artifact at the phase where it is promised. If the contract says a
later page or snapshot must not be imported yet, inspect its absence after the
first step, before any follow-up invocation can make that same artifact valid.
When the operation must preserve existing work on denial, stale input, or
replay, start with nonempty relevant state and compare its independent values
and multiplicity before/after, including deadlines, targets, and neighboring
work where promised. A fresh empty store cannot prove preservation; filtering
by the expected result can hide extra or lost effects.

For an isolated single invocation against clean state, trust isolation.
Do not add snapshots, correlation filters, other producers or control calls
just to prove causality. Only where existing artifacts, intermediate phases
or multiple contractually required actions could satisfy the same check,
distinguish the relevant transition with the smallest sufficient evidence:
preserved identity on replay, newly completed rows on resume, or settlement
for the intended delivery when several are present. Reuse known arrange
values. Keep exact cardinality; never filter away unexpected effects.

For externally visible duplicate/retry guarantees, distinguish attempts from
accepted effects. If the promise is no second outbound request after an
uncertain result, a count of created records or successful responses cannot
prove it: a second rejected attempt leaves those counts unchanged. Observe
requests at the real external protocol boundary through the test-owned
[Service](infrastructure.md#external-http-services), not through spies on
production methods. Assert direct persisted outcomes independently.

For promised persistence across restart, end the original instance through
its supported lifecycle, then compose a fresh real application over the same
isolated store. Observe the named public behavior or artifact across the
transition. Do not start a parallel instance, reuse the old runtime, or rebuild
the state as a substitute for restart.
For promised shutdown with work in flight, establish that state and observe
public completion or settlement with deterministic signaling. Neither is a
test of generic startup or infrastructure. Use the minimum required phases;
report a missing supported boundary instead of adding private hooks or waits.

Do not assert internal calls or manufacture a combined result object. Keep
natural observations separate when they are naturally separate, but do not
mark the matrix row `covered` merely because one of several promised outcomes
is asserted.

For paginated or bulk work, make the fixture span at least two pages/batches
and compare the complete relevant artifact collection after the operation,
including cardinality and any contractual ordering or multiplicity. A returned
count and the last item do not prove that earlier pages were processed. Prefer
a small page/batch limit supplied through supported application configuration
or a protocol-compatible test environment, plus enough items to cross that
limit; arrange and inspect them through bulk-capable repositories. Do not
patch the application, replace the internal dependency, or change a public
contract merely to shrink the page. If the limit is fixed and no legitimate
seam exists, use the smallest real cross-page setup, report its cost, or ask
separately about a general production configuration seam. Do not claim a
single-page test proves pagination.

## Independent-encoding pass

Trace every input and expected value in a covered row to test-owned data or an
authoritative literal. Production `Settings`, DTOs, schemas, defaults,
constants, validators, codecs, registries, and private algorithms may compose
the application or annotate an actual value, but must not calculate the input
boundary or oracle.

Trace arranged values through Service and repository return types, not just
direct imports in test functions. An arrange helper that builds test-owned
external data returns a test-owned record or natural wire value, not a
production DTO re-used for its ID, timestamp, or defaults. This does not ban
types required by a supported invocation or annotations of actual results.

For configuration-controlled behavior, bind the explicit override and its
independent expected value together in parametrization or a test-owned immutable
case context. The test may request the indirect production-settings fixture to
select composition, but does not read it to rediscover the value it supplied.
When requirements promise only a public invariant such as stable selection,
do not copy the current hash/ranking/selection algorithm into test support to
predict one implementation-specific result.

Counterfactually ask whether changing only the production constant/default/
codec/algorithm would also change the expected value. If so, the test has a
shared oracle and is not `covered`.

Also ask whether removing an undesirable but explicitly tolerated outcome
would break the test. If it would, the test asserts more than the contract
promises. Keep that case `unsourced` unless an independent accepted requirement
turns the tolerated possibility into a required result.

## Counterfactual source pass

For an opaque external target use public contract variations and observable
counterexamples instead of inaccessible conditions. State the narrower proof.

Inspect every application-owned condition in scope that can change a public
response or direct artifact. Ask which collected case would fail if the
condition were deleted, inverted, moved across an external call, or scoped to
the wrong actor/identity member.

- If an authoritative result would change and no test distinguishes it, add a
  `missing` or `partial` row.
- If all changes collapse to an already protected public result, do not add a
  branch test.
- If expected truth is not authoritative, add an `ambiguous` source candidate
  rather than copying implementation behavior into the oracle.

Mutation tooling may be used only as an optional isolated probe. It never
replaces this reasoning, modifies the user's working tree, or authorizes
production changes during review/audit.

## Scoped contract drift

For `write`, `develop`, and semantic `repair` (not the purely structural path
above), compare the requested/current contract
with every existing case in the complete owning component before editing:

- added behavior creates new forward rows;
- changed behavior updates its oracle and searches for contradictory old rows;
- removed or disabled behavior searches for tests that still assert it;
- renamed routes/discriminators/aliases require authority for both old and new
  identities;
- a shift between synchronous response, dispatch, worker execution, and later
  delivery moves ownership to the appropriate component rather than extending
  one test across phases.

Limit this pass to the requested owning component and changed shared support.
It is not permission for an unrelated full-suite refactor.

## Completion report

Where the scenario gate applies, state what the last independent search
found, which gaps were closed and verified, and why any remain open.

Report the selected boundary, authoritative sources, matrix counts by status,
resolved source-only candidates, excluded non-contract surfaces, collected
node evidence, executed checks, and remaining blockers. A green suite,
operation-directory census, primary `test_contract`, or clean deterministic
lint is evidence but never sufficient for semantic completeness.

For each covered operation, confirm that the final collected cases protect its
applicable dimensions and complete positive/negative artifacts. State any
scope conflict separately from the five matrix counts; a policy disagreement
is not a green or excluded test case. If semantic review items remain
unreconciled, report them as remaining review work instead of treating a zero
diagnostic exit code as a coverage result.

Also inspect real protocol/library defaults: `get`, `drain`, or `no_wait` does
not establish no-wait behavior when it inherits timeout/retry/backoff/quiet-window
waiting. Apply [No sleeping, retries, or wall-clock waits](infrastructure.md#no-sleeping-retries-or-wall-clock-waits).
Only **non-messaging I/O** may use the smallest documented positive timeout when
zero is invalid or means unlimited, with that unavoidable bound reported.
Messaging requires a supported deterministic-completion and genuine no-wait
seam; without one, report an observability blocker. No minimum-timeout fallback,
elapsed window, polling, or sleep is permitted for messaging.
