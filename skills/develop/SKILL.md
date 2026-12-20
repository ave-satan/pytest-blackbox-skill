---
name: develop
description: Implement or change Python application behavior through a contract-first, test-first black-box pytest workflow. Use whenever the user asks to build or fix an HTTP, JSON-RPC, or WebSocket API, CLI command, job, scheduler, worker, message handler, or observable integration, even when tests are not mentioned explicitly. Do not use for test-only coverage, test-suite repair, pure refactoring, or read-only review/audit.
---

# Develop With Pytest Blackbox

Read the complete [shared policy](../../core/POLICY.md) and follow its mandatory trigger map. Before support or implementation design, read [Contract-first test-first workflow](../../references/contracts.md#contract-first-test-first-workflow) and [Requirements-first business cases](../../references/contracts.md#requirements-first-business-cases). Finish confirmed onboarding before test edits when policy is absent.

Apply the [scenario gate](../../references/reconciliation.md#scenario-gate) before edits, on the red case set and again during verification. Keep the task plan aligned to these phases:

1. **Contract:** show the requirements-derived business-case catalog first, even without implementation. Then read and apply the full scoped [reconciliation protocol](../../references/reconciliation.md), including owning-component contract drift, scope conflicts, layout roles, and forward/reverse authority. Resolve material ambiguity before encoding expected truth.
2. **Red:** write all currently known scoped cases and support before production behavior. Follow the canonical workflow's meaningful-red, registration-only skeleton, and unexpectedly-green gates. Keep business/domain-rejection cases separate from mandatory applicable validation/access/technical-error/metrics and dedicated aspects.
3. **Green:** implement the smallest cohesive authorized change for the current matrix. Keep the catalog live; newly clarified authoritative cases get tests/red before their corresponding behavior, not retrospective expectations.
4. **Verify:** reconcile final collected names/owners bottom-up; run focused collection/execution and scoped `audit_suite.py` using [running checks](../../references/tooling.md#running-checks). Resolve applicable semantic items, run broader checks proportionate to risk, and reconcile every complete promise to distinguishing evidence.
5. **Refactor and final:** refactor only while green, rerun affected checks, and use [Completion report](../../references/reconciliation.md#completion-report), including all five status counts and red/green execution evidence. Final-tree tooling cannot prove chronology.

Do not weaken tests to follow implementation, add test-only production seams, expand the feature, or refactor unrelated legacy tests. Pure behavior-preserving refactoring uses green-before/after, not manufactured red; test-only work routes to `write`/`repair`, and read-only evaluation to `review`/`audit`.
