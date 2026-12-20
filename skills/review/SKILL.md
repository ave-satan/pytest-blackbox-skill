---
name: review
description: Perform a focused read-only review of specified black-box pytest tests, test-support files, or a test diff. Use when the user asks for findings about correctness, contract coverage, or pytest-blackbox conformance in a bounded scope. Do not use for writing fixes or auditing the whole suite or complete application surface.
---

# Review Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md), [reconciliation applicability](../../references/reconciliation.md#applicability-and-structural-preservation), and [review checklist](../../references/review-checklist.md). Follow applicable canonical sections; keep the requested files/diff/bounded surface read-only.

Inspect enough real registration/composition to verify the claimed boundary without converting a focused review into a full audit. Use focused verification for affected promises, preservation for green structural changes, and full reconciliation only for an explicit completeness goal within scope. Report discovered unsupported expectations separately.

If policy is missing, use read-only discovery with confirmed temporary choices, not automatic onboarding writes. Lead with prioritized evidence-backed findings and exact file locations; report boundary, executed checks, evidence at the selected depth, and residual questions. Never edit without separate authorization or imply whole-suite completeness.
