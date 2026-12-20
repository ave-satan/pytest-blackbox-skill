# Review checklist

Use the [shared routes](../core/POLICY.md#required-reading-by-task) once, at the selected [depth](reconciliation.md#applicability-and-structural-preservation). This is an internal cross-check, not an extra report.

- Scope: correct target, state access, active decisions, exclusions and authorization? Check actual entrypoints and registrations, not directory names.
- Evidence: would the case fail for a plausible broken implementation? Check decisive conditions, complete outcomes, independent values, meaningful controls and any expected failures. Do not infer chronology from the final tree.
- Ownership: trace public capabilities through fixture dependencies, factories, actual runtimes and cleanup. Verify who creates, mutates, observes and resets each resource, including hidden defaults and waits.
- Checks: reconcile relevant manual prompts against real evidence, not static names. Confirm execution scope independently of review depth, including [final run](performance.md#final-run) when triggered.
- Close with [finding resolution](resolution.md) and the [appropriate report](reconciliation.md#completion-report). No speculative errors, repeated resolved issues or silent blockers.
