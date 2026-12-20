# Semantic reconciliation

## Applicability and structural preservation

Choose by goal, not diff size. These routes limit evidence gathering, never permissions. Apply the [policy](../core/POLICY.md#required-reading-by-task) to the work actually done.

- **Full within scope:** new/changed application behavior or a new operation, feature-wide coverage, explicit coverage/conformance audit or refactor to full policy compliance. Read this protocol in full. An explicit completeness goal wins even for a green tree.
- **Focused:** adding a case for an existing promise, repairing a failure, or reviewing a bounded diff. Read [authority](#authority-boundary), [drift](#scoped-contract-drift) and [reporting](#completion-report). Trace the affected promise to its source and back to actual nodes, including related old cases and shared consumers. Verify independent inputs, decisive conditions, complete direct effects and what defect each changed assertion detects. Consult the corresponding sections below for affected dimensions, layout, defects or exclusions. No unrelated census, matrix publication or repeated fresh search. Escalate to full for newly implicated behavior in scope; ask before expanding the assignment.
- **Preservation:** green behavior-preserving restructuring or its review, even suite-wide. Verify green before/after, collected cases including parameter rows, assertions (values, boundaries, multiplicity), invocation, [layout](#layout-role-pass), support direction, privacy and resource lifecycle. No manufactured red. If expected truth, arranged state or composition semantics change, use focused or full as above. Without baseline evidence do not claim preservation.

Every route reports discovered unsupported expectations separately and verifies changed work through the command's checks. [Final execution scope](performance.md#final-run) is independent of semantic depth. Neither a limited review nor a successful rename certifies complete coverage.

## Requirements-first starting point

Show the [business cases](contracts.md#requirements-first-business-cases) before support design. Keep domain rejections with their rules; map validation, access and technical aspects separately. Use specified identities and planned nodes until real registrations and collection exist. Add newly clarified cases before implementing their behavior.

## Authority boundary

Use product requirements, accepted decisions and independent public protocols. Registration proves existence, not expected outcomes; code, green tests and live observations are candidates, never authority. A safer implementation must not fail just because a tolerated risk disappeared. Ask about observable unresolved promises, never require adverse outcomes without authority.

Follow [state access](configuration.md#external-targets) for prerequisites and observations. A prerequisite publication does not prove consumer behavior. For opaque targets substitute versioned public inventory and observable variations for registrations and source. Report limits. Label snapshot baselines separately: neither observations nor accepted risks close gaps.

## Scope conflict gate

Apply [coverage decisions](configuration.md#coverage-registry) after inventorying matching actions. Report unselected operator SSR workflows outside coverage counts. Registration or a functional HTML submission alone does not override focused SSR scope. If an exclusion reaches a mandatory API, job, scheduler, handler or selected workflow, report the exact conflict and request a decision. Continue independent work without overriding policy or certifying disputed coverage.

## Transient evidence matrix

Keep working notes, not a registry. Map each scenario once: operation, authority, initial state/actor, one action or shortest promised sequence, response and direct effects (including absence/preservation), collected node with parameter ID or gap, and status. Identify which assertion distinguishes each independently breakable promise. Planned IDs, probes, fixture prerequisites and live acceptance are not collected cases. Narrowing live checks does not narrow automated requirements.

Separate three views:

- Requirements: `covered` (one collected case distinguishes the whole promise), `partial` (relevant case leaves promised observations unprotected), `missing` (no case for that scenario), `ambiguous` (in-scope promise lacks authoritative expected truth). Count these four once per scenario, never per branch or node. Keep source-only candidates outside the denominator until their scope is established; unresolved material candidates block completeness.
- Reverse authority: count `unsourced` nodes with unsupported assertions, even inside otherwise valid cases. Neither these nor labeled observations add requirements.
- Execution: passed, failed, errored, skipped, XFAIL, XPASS or not run; note affected rows. Assertion strength is not demonstrated compliance. Skips and expected failures do not verify behavior.

## Known defects

Keep the correct oracle and report the failing case by default. Only with
explicit user authorization for a confirmed defect reproduced on this
implementation may the exact affected case or parameter carry a temporary
`xfail` with `strict=True`. Record the defect, reproducer, expected result,
exact observed deviation and removal condition. Never transfer the exemption
to another implementation.

Run the case. Match only that manifestation; unrelated mismatches, setup,
transport and cleanup failures must still fail. A blanket assertion failure
match is insufficient. If the defect cannot be isolated, leave the test red.
An unexpected pass must fail the run; on fix remove the exemption and rerun
the unchanged contract check. A fully distinguishing case can be `covered`
while execution is XFAIL and the product remains defective. Checks bypassed
by an early xfail do not count toward coverage.

## Scenario gate

For full work only:

1. Before editing, enumerate all scoped scenarios including non-business aspects; compare with existing evidence. Do not defer known cases.
2. Collect, run where possible and verify. Independently re-derive scenarios from requirements without using the previous matrix or test tree as a starting point. Challenge against registrations and source conditions (public variations for opaque targets), then compare with actual parameter IDs and assertions. In development do this before implementation and again after; new behavior returns to [red](contracts.md#contract-first-test-first-workflow).
3. Close all feasible authorized gaps without waiting for a prompt. Recheck affected rows and repeat the independent search for invalidated promises, including shared effects. Stop when no actionable gaps remain or progress is blocked. In read-only mode compare once, never edit. Keep blocked statuses and use [resolution](resolution.md); do not retry unchanged blockers.

## Bidirectional reconciliation

Match every scoped promise to a distinguishing case, and every collected behavior case (including old ones) back to authority or a labeled observation. Look for obsolete features, documentation routes, aliases and compatibility assertions without a requirement.

## Layout-role pass

Map public registration/invocation to surface → optional domain → terminal operation → category using [layout](contracts.md#operation-coverage-and-layout). Under preserve, verify the roles in existing vocabulary. Recheck bottom-up against final collected IDs and actual fixture/helper consumers. Shared runners, queues or effects do not merge operations. Respect the flat health exception. Keep entrypoint and representative node evidence per affected terminal; unknown ownership blocks conformance independently of coverage. No path registry.

## Scenario-dimension pass

Before design consider the following for each operation. Keep applicability internal; surface material exclusions, missing prerequisites and unresolved decisions, not a checklist of N/A rows. Add a case only for an independently observable difference, never a Cartesian product. Identify arrangement, invocation and independent observation early. Reconstruct evidence in review, not historical intent.

- domain outcomes, independent credentials/roles/denials, validation, technical errors, metrics and direct effects;
- actor, owner, tenant, session, application, or namespace isolation;
- entity lifecycle and absent/present/pending/final/stale state;
- compound identity with one member changed;
- competing interpretations of the same public input;
- first use without an undocumented prerequisite;
- contractual ordering, including ties and page boundaries;
- time, local date, timezone, deadline, expiry, and TTL boundaries;
- behavior-affecting configuration;
- state captured before an external call and revalidated after it;
- synchronous response, dispatch, worker execution, and later delivery phases;
- batch homogeneity, mixed outcomes, cardinality, and duplicate multiplicity;
- repetition only when an authoritative sequence (including rate limiting) requires it;
- concurrency only when both authoritative and enabled by project policy.

Choose inputs where plausible interpretations produce different public
results: multibyte text whose UTF-8 byte length crosses a limit while its
character count does not, one entity's ID equal to another's name, or a token
valid in two overlapping formats. Consider numeric strings, UUID-shaped names,
reserved prefixes, sentinel values and names whose UTF-8 byte length exactly
matches a fixed-width ID. Assert the specified unit, precedence or
rejection via the resulting selection, error or effect. If the contract does
not resolve the collision, mark it ambiguous rather than copying parser order.

When first use must work, arrange fresh valid state and invoke once without a
prior read or lazy warm-up, including in fixtures. Check preliminary operations
for side effects that could create, refresh or consume the state under test.
Under `direct` prebuild
only legitimate prerequisites; under `public` retain necessary public setup
and observe afterward. If setup inevitably warms the state, report the gap;
do not bypass access rules or retry the action to make it work.

When ownership matters, check whether actor A’s artifact can wrongly affect B for the same resource.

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

For an atomic bulk operation, verify the full collection without inventing pages.
When testing pagination or batching itself, span at least two real pages/batches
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

Derive expected order independently from the promised keys and direction.
Insert records in a deliberately conflicting order where controllable. Place
equal primary sort values across a page cut and distinguish any promised
tie-breaker. Without a total order, check ordered groups without inventing
an order among ties. For a promised complete traversal, verify exact membership and
multiplicity across pages. For top-N without a stable selection guarantee,
require every better-ranked item and accept any eligible subset of the tied
group filling the remaining slots, with no worse-ranked items.
Use multiple tested requests only for a specified sequence, otherwise arrange
each page independently under the [invocation rules](contracts.md#scope-and-invocation).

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
- If expected truth is not authoritative, flag the source candidate for an authority decision
  rather than copying implementation behavior into the oracle.

Mutation tooling may be used only as an optional isolated probe. It never
replaces this reasoning, modifies the user's working tree, or authorizes
production changes during review/audit.

## Scoped contract drift

Compare affected expectations with existing cases before editing. For full work inspect the complete owning component and changed shared support; for focused work follow the changed promise across related consumers. Check additions, changes, obsolete assertions, renamed aliases/discriminators (both identities), and shifts between response, dispatch, execution and delivery. Keep phases separate. Do not turn drift discovery into unrelated refactoring.

## Completion report

Lead with findings or outcomes, verification and remaining blockers. Give scope, material exclusions, unresolved conflicts and needed decisions. Report only changed or disputed evidence unless more detail is requested.

- Preservation: summarize baseline and correspondence. Focused: identify the affected promise, node and distinguishing check. Neither needs global counts.
- Full: give [four requirement counts, unsourced node count and execution separately](#transient-evidence-matrix), including zeros, source and collected evidence, known defects, last independent search and gaps closed or blocked. No completeness claim with partial, missing, ambiguous or unsourced evidence, unresolved authority, ownership or applicable semantic checks.

Report the [final run](performance.md#final-run) when required. Green execution, directory presence or clean lint alone never proves completeness.
