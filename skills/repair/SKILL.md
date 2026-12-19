---
name: repair
description: Repair failing, flaky, invalid, or poorly composed black-box pytest tests and their test-support code, including behavior-preserving structural conformance refactors. Use when an existing contract test suite is broken, nondeterministic, or needs an authorized scoped correction. Do not use to add unrelated coverage, change production behavior, or perform a read-only review or full audit.
---

# Repair Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md) and follow its mandatory trigger map. Finish confirmed onboarding before test edits when policy is absent. Repair changes only tests/test support, never production.

1. Establish the smallest relevant baseline and classify the task. Reproduce failing/flaky cases and distinguish application defect, contract mistake, support/environment failure, leaked state, or nondeterminism. For a green structural correction, record the authorized objective/finding and focused green baseline; do not manufacture red.
2. Choose the [reconciliation applicability path](../../references/reconciliation.md#applicability-and-structural-preservation). A full refactor to this policy uses the [scenario gate](../../references/reconciliation.md#scenario-gate), including filling authorized gaps. Pure structural preservation verifies case/assertion correspondence, invocation/boundary, truthful owners/names, dependency/privacy/lifecycle preservation, and green-before/after. It does not re-prove whole-component authority/coverage or run unrelated scenario/counterfactual censuses. Any real behavior, oracle, state, or composition change uses full scoped reconciliation for affected promises and owning-component drift.
3. Fix only the authorized test/support issue. An application defect or missing production composition seam is a blocker requiring separate production authorization. Report actually discovered unsupported/pre-existing expectations separately; the structural path never licenses silently retaining them or expanding the repair.
4. Rerun focused collection/execution and scoped `audit_suite.py` per [tooling.md](../../references/tooling.md), including changed shared support. Resolve applicable items for the chosen path and run broader checks proportionate to risk. Report the preservation evidence or full matrix report, changed files, commands/counts, pre-existing findings, and blockers. A clean command alone is not semantic clearance; limited repair is not whole-component coverage/conformance certification.
