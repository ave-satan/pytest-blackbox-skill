---
name: write
description: Design and add new black-box pytest contract tests for Python application behavior or an explicitly external characterization target, including an explicitly test-only future contract that may remain meaningfully red. Use when the user asks only to test or add coverage for an HTTP, JSON-RPC, or WebSocket API, CLI command, job, scheduler, worker, message handler, or observable integration contract. Do not use when the same task authorizes production implementation; use develop for that test-first workflow. Do not use merely to repair existing failing tests or to perform a read-only review or full audit.
---

# Write Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md) and follow its mandatory trigger map. Finish confirmed onboarding before test edits when policy is absent.

1. Before support design, show the [requirements-first business cases](../../references/contracts.md#requirements-first-business-cases), including specification-only future behavior. Keep the catalog live from authoritative clarifications; category separation does not defer known non-business cases.
2. Apply the full scoped [reconciliation protocol](../../references/reconciliation.md) before editing: requested surface and SSR boundary, scope conflicts, complete owning-component contract drift, bidirectional authority, scenario/promise/independence/counterfactual passes, and truthful layout owners.
3. Add the smallest complete public-boundary case/support set without production changes. After the final case set, reconcile collected names bottom-up and run focused collection/execution plus scoped `audit_suite.py` as specified in [tooling.md](../../references/tooling.md). Reconcile applicable semantic items explicitly.
4. Repeat the [scenario gate](../../references/reconciliation.md#scenario-gate) through verification, then use [Completion report](../../references/reconciliation.md#completion-report); do not claim completeness with unresolved status rows, policy conflicts, ownership evidence, or semantic items.

If tests expose an application defect, retain meaningful red and report it. Production work requires separately authorized `develop`. For an absent future boundary, collection/missing-symbol/`404` red proves registration absence only: report scenario-oracle strength as unverified, do not add a production skeleton, and do not call the whole matrix meaningfully red. Do not turn focused coverage into a full-suite audit/refactor.
