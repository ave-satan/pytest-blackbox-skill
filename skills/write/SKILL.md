---
name: write
description: Design and add new black-box pytest contract tests for Python application behavior or an explicitly external characterization target, including an explicitly test-only future contract that may remain meaningfully red. Use when the user asks only to test or add coverage for an HTTP, JSON-RPC, or WebSocket API, CLI command, job, scheduler, worker, message handler, or observable integration contract. Do not use when the same task authorizes production implementation; use develop for that test-first workflow. Do not use merely to repair existing failing tests or to perform a read-only review or full audit.
---

# Write Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md) and follow its mandatory trigger map. Finish confirmed onboarding before test edits when policy is absent.

1. Choose [depth](../../references/reconciliation.md#applicability-and-structural-preservation). For a feature or new operation show [business cases](../../references/contracts.md#requirements-first-business-cases) first and apply the full scenario gate. For an isolated case identify the affected promise and related evidence.
2. Add the smallest complete case/support set. Reconcile final layout and run focused collection/execution plus [scoped audit](../../references/tooling.md#running-checks). Evaluate applicable semantic prompts at the chosen depth.
3. [Report](../../references/reconciliation.md#completion-report) what the tests distinguish and any gaps. Keep meaningful red unless [known defects](../../references/reconciliation.md#known-defects) applies. Missing symbols or 404 for future behavior prove absence only, not oracle strength. No production skeleton or fixes; those require authorized development.
