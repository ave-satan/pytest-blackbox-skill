---
name: repair
description: Repair failing, flaky, invalid, or poorly composed black-box pytest tests and their test-support code, including behavior-preserving structural conformance refactors. Use when an existing contract test suite is broken, nondeterministic, or needs an authorized scoped correction. Do not use to add unrelated coverage, change production behavior, or perform a read-only review or full audit.
---

# Repair Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md) and follow its mandatory trigger map. Finish confirmed onboarding before test edits when policy is absent. Repair changes only tests/test support, never production.

1. Establish the smallest relevant baseline and classify the task. Reproduce failing/flaky cases and distinguish application defect, contract mistake, support/environment failure, leaked state, or nondeterminism. For a green structural correction, record the authorized objective/finding and focused green baseline; do not manufacture red.
2. Choose [depth by objective](../../references/reconciliation.md#applicability-and-structural-preservation). Preserve valid evidence during full conformance refactors, including the scenario gate. A move alone needs preservation, a corrected assertion needs focused verification.
3. Fix only authorized test/support issues. Report application defects or missing composition seams separately; follow [known defects](../../references/reconciliation.md#known-defects).
4. Rerun focused collection/execution and [scoped audit](../../references/tooling.md#running-checks), including changed support. Evaluate relevant prompts, apply the [final run](../../references/performance.md#final-run) rule and [report](../../references/reconciliation.md#completion-report) corrections, evidence and remaining issues.
