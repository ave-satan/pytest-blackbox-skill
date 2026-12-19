---
name: lint
description: Run deterministic, machine-checkable pytest-blackbox policy diagnostics without claiming semantic coverage completeness. Use when the user asks for a fast static policy check or lint pass. Do not use as a substitute for a full semantic audit.
---

# Lint Pytest Blackbox Tests

Read the complete [shared policy](../../core/POLICY.md) and [tooling reference](../../references/tooling.md). Run `../../scripts/lint_suite.py <project-root>` in auto mode unless fallback/enhanced is explicitly requested.

Pass named owning test paths through repeatable `--scope`; omit scope only for an explicitly project-wide lint pass. The checker still indexes the whole suite for cross-file evidence. If policy is missing, the shared read-only discovery/temporary-policy path does not authorize config or dependency writes.

Report mode, errors and active warnings. Check relevant inline decisions in source or JSON `annotated` when evidence changes; do not repeat resolved warnings. Lint emits no `SEM*`, inventories no public contracts, and proves no semantic completeness. Route bounded semantic review to `review`; only an explicit full-suite/complete-component audit selects `audit`.
