---
name: upgrade
description: Apply release-specific Pytest Blackbox migrations to an existing configured project after the plugin is updated. Use when the user asks what changed, requests a project migration, or wants local test tooling aligned with a newer plugin release. Do not use for ordinary test repair, new coverage, or a full audit.
---

# Upgrade an Existing Pytest Blackbox Project

Questions about changes, impact or recommended actions are read-only previews.
Apply migrations only on an explicit request to migrate or align the project.
Read the [changelog](../../CHANGELOG.md) headings and relevant release sections;
inspect the nearest `[tool.pytest-blackbox]` for project-specific requests. Determine the relevant release
interval from the user's stated previous version or reliable host metadata. If
the previous version is unknown for a migration, evaluate the changelog's idempotent conditions
against the project and ask only when that uncertainty changes an action.

By default, use only actions in released version sections inside that interval.
Include `[Unreleased]` only when the user explicitly asks to preview or apply
migrations from a source checkout; make that status visible. A preview is
read-only and never implies permission to apply the actions.

Apply only matching entries under **Existing-project actions**:

- preserve each action's condition, no-op, and **Do not** boundaries;
- when a later action explicitly **Supersedes** an earlier one, apply only the
  final form and skip transient artifacts required solely by the older action;
- show exact configuration and dependency changes before mutation;
- never infer an O capability such as managed dependencies;
- treat an already-satisfied action as complete without rewriting it;
- do not record the plugin release number in project configuration unless a
  future changelog action explicitly changes the schema.

This is a targeted migration, not a fresh onboarding or full-suite audit. Run
only the discovery, lint, focused tests, or package-manager checks needed to
validate the selected actions. When an action names semantic verification,
follow the applicable [canonical policy routes](../../core/POLICY.md#required-reading-by-task).
Use the affected owners and their reachable support as the scope, not just
files in the diff. A clean lint result cannot complete a semantic action.

Report the release interval, changed files, and one result per action ID:
applied with validation evidence, already satisfied with evidence, not
applicable with a reason, or blocked/unverified with the missing prerequisite
or check. For a read-only preview, report matching actions as would apply and
state which validation remains for execution. Do not claim completion for a
partially applied action.
