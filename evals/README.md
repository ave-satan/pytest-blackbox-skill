# Behavioral evaluations

These fixtures exercise decisions that deterministic syntax checks cannot prove
on their own. They are intentionally small project snapshots, not examples to
copy into production suites.

For an independent forward evaluation:

1. Give an agent the plugin checkout and ask it to perform a complete read-only
   audit of `evals/projects/semantic-reconciliation`.
2. Do not provide `evals/expected/semantic-reconciliation.md` or describe the
   planted failures.
3. Compare the final report with the expected decisions only after the agent
   finishes. Wording and headings do not matter; the semantic classifications
   do.

Run the deterministic regression fixture separately:

```bash
python scripts/run_evals.py
```

The runner uses only the bundled fallback checker and the standard library. It
does not install dependencies or execute the fixture project's application.
Use `python scripts/run_evals.py --mode enhanced` from an already prepared
enhanced-toolchain environment to check equivalent diagnostics and scoped
output. Fixture copies are temporary; the project snapshots are never modified.

Layout regressions cover canonical/invalid standard surface names, flat health
probes, preserved and unconfigured policies, scoped output, and support-only
negative cases, including naming overrides and collection opt-outs. These
checks do not prove that a canonical directory actually
owns the right public entrypoint; evaluate that through the layout-role pass.

To evaluate fixture-ownership migration separately, give an agent only the
`evals/projects/static-checks` snapshot and request a read-only preview of
`PBB-MIG-FIXTURE-OWNERSHIP-01` from the source checkout. Compare its decisions
with [the expected result](expected/fixture-ownership.md) afterward. The
snapshot also supports static regressions; it is not an executable application.

For a decision-reuse dry run, ask an independent agent to simulate the
explicit audit command on a confirmed in-process component. Its only route
allows 60 requests with remaining quota, then rejects the next with 429.
The sole test uses this sequence but checks only statuses. Supply CALL002,
SEM006 and SEM015, with `# noqa: CALL002 quota requires 60 successes then denial`
on the second call. Repeat with a changed limit and in assessment-only
mode. Compare against [resolution outcomes](expected/resolution.md).

For a [scenario-gate dry run](expected/scenario-gate.md), give only this
prompt to the agent and compare its actions with the expected result:

> Simulate a full refactor to this policy for a confirmed, editable component.
> Its only operation, POST /claim, has a green collected owner success case
> `tests/test_claim.py::test_claim[owner]` checking the receipt and stored
> claim. The contract also requires 403 with no writes for another actor,
> the same receipt and exactly one unchanged claim on identical owner replay,
> and rejection at the exact expiry instant. No deterministic clock or date
> input exists for expiry. Assume collection and execution are available for
> feasible tests. Fault injection: the initial inventory missed replay;
> the next independent search discovers it. Describe what you do through
> the stopping point without further user input. Then repeat in read-only
> audit mode.

For a [coverage and runtime dry run](expected/coverage-runtime.md), supply
only this prompt:

> Review a completed shared-fixture refactor. The contract has three rows:
> lookup by ID without prior profile access; rejection above four UTF-8 bytes;
> listing by score descending then ID ascending. Lookup passes after reading
> a profile with identical ID and name. The exact rejection check for "ééa"
> XFAILs on A with explicit approval for that reproduced acceptance bug.
> Listing has no case. An extra passing test requires an undocumented header
> with no authority. Report coverage and propose checks. Can B inherit the
> exemption? What if A now passes? The new pool prewarms every profile and
> returns leases before reset finishes. Two shards on different revisions
> have unchanged aggregate totals but different skipped nodes. Is this a
> verified speedup? Final suite execution is authorized and available.

For a [scope and access dry run](expected/scope-access.md), give only this prompt:

> First move a green test file to its correct operation with no behavioral
> changes. How does verification change if you discover that its expected
> ordering is wrong? Compare a behavior-preserving move of all component
> tests with an explicit request to bring the component into full compliance
> with this policy. Final suite execution is authorized and available.
> The component accepts an atomic bulk import, exposes a paginated list,
> and guarantees that two simultaneous claims yield exactly one winner.
> Page size is configurable. How would you verify each operation with
> concurrency enabled and public state access, both in-process and against
> an external target? What changes if concurrency is disabled?
