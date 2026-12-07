---
name: review
description: Perform a focused read-only review of specified black-box pytest tests, test-support files, or a test diff. Use when the user asks for findings about correctness, contract coverage, or pytest-blackbox conformance in a bounded scope. Do not use for writing fixes or auditing the whole suite or complete application surface.
---

# Review Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md), [reconciliation applicability](../../references/reconciliation.md#applicability-and-structural-preservation), and [review checklist](../../references/review-checklist.md). Follow applicable canonical sections; keep the requested files/diff/bounded surface read-only.

Inspect enough real registration/composition to verify the claimed boundary without converting a focused review into a full audit. For behavior/oracle/state/composition changes, apply full reconciliation to the affected promises: reviewed cases back to precise authority, claimed requirements forward to selected nodes, and applicable semantic passes. For a purely green structural diff, use the preservation path rather than unrelated coverage discovery. Report actually found unsupported expectations separately in either path.

If policy is missing, use read-only discovery with confirmed temporary choices, not automatic onboarding writes. Lead with prioritized evidence-backed findings and exact file locations; report boundary, executed checks, appropriate matrix/preservation evidence, and residual questions. Never edit without separate authorization or imply whole-suite completeness.
