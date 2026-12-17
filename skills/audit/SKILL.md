---
name: audit
description: Perform a complete semantic and structural audit of a black-box pytest suite or an explicitly named full application component surface. Use only when the user asks for a full, complete, or whole-suite coverage and conformance audit. Do not use for ordinary test writing, repair, or a focused file or diff review.
---

# Audit Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md), full [reconciliation protocol](../../references/reconciliation.md), and [review checklist](../../references/review-checklist.md); follow all applicable canonical-reference routes. Apply [finding resolution](../../references/resolution.md) throughout. The explicit audit command includes scoped safe fixes. Keep assessment-only requests and explicit no-edit runs read-only.

1. Confirm the whole-suite or explicitly named complete-component boundary. Inventory final reachable/registered framework actions, including synthesized actions; classify mandatory operations, selected SSR workflows, and explicit exclusions through the canonical scope gate. Topology is a bootstrap invariant, not an operation.
2. If policy is missing, use [read-only discovery and temporary decisions](../../references/configuration.md#read-only-discovery). Confirm material temporary choices, particularly concurrency and generalized SSR depth/workflows; report absent config and the limited temporary boundary. Do not write config/install dependencies; persistent onboarding needs separate authorization.
3. Apply every scoped reconciliation pass and applicable checklist section. Cover census and scenarios independently; trace every collected case to authority and every complete positive/negative/bulk promise to distinguishing evidence. Source-only/tolerated behavior is not an oracle.
4. Read [tooling.md](../../references/tooling.md) and run `../../scripts/audit_suite.py <project-root>` unscoped for a whole-suite audit. A complete named component uses repeatable `--scope` for its entire owning directory and all shared support it uses, never a convenient sample. Separately run relevant pytest collection/execution and project lint/type checks when environment/scope allow. Reconcile every emitted applicable `SEM*`; deterministic success is insufficient.
5. Resolve findings within authority and recheck before closing. Report prioritized file-specific findings and the [completion evidence](../../references/reconciliation.md#completion-report), including all five status counts, exclusions, warnings/manual items, and blockers. No completeness claim with unresolved statuses, conflicts, ownership evidence, or applicable semantic work.

For large functional surfaces, independent subagents are optional when available and authorized; the primary agent owns census, policy decisions, reconciliation, and final findings. Delegated reviewers report to the primary agent; only authorized writers repair.
