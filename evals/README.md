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
