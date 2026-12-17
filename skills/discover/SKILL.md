---
name: discover
description: Onboard or refresh pytest-blackbox policy for a Python project. Use when project configuration is missing, the user asks to connect pytest-blackbox, or project-wide testing choices need rediscovery. Do not use for ordinary test writing, repair, review, or audit in an already configured project.
---

# Discover Pytest Blackbox

Read the complete [shared policy](../../core/POLICY.md) and [configuration reference](../../references/configuration.md) before acting. Read [tooling.md](../../references/tooling.md) before executing analysis/install commands.

1. Run `../../scripts/discover_project.py <project-root>` through a compatible interpreter under configuration's read-only safety boundary. Evidence is a proposal, not authority. Invalid policy or unparseable source fails closed; propose only an exact minimal repair of invalid keys/rules, never reset unrelated valid choices.
   Confirm the [target and effective state access](../../references/configuration.md#external-targets) together. Preserve explicit choices on refresh; omission means in-process for target and a target-dependent default for access. Recalculate omitted access after any target change before showing the patch. Never carry a proposed direct default into external mode without explicit consent. For explicit [external characterization](../../references/configuration.md#external-targets), confirm the isolated public boundary and lifecycle without contacting it. Do not infer this choice from Compose or enable Compose as a side effect.
2. Determine why discovery was entered. Automatic handoff for review, audit assessment or lint permits only safe scanning and explicitly confirmed temporary material decisions for that task. Report missing/invalid policy and limitations, return without config/install writes, and do not demand persistent onboarding to finish assessment. [Full audit corrections](../../references/resolution.md#authority) require confirmed onboarding before edits.
3. For user-requested onboarding/refresh or an authorized mutating test workflow, resolve only material ambiguous project choices. First onboarding explicitly confirms concurrency (recommend `false`); refresh preserves a valid choice and asks only if absent or contradicted. For internal operator SSR ask generalized depth and, for `focused`, business workflows; preserve valid refresh choices. Number questions sequentially. Ask once about the managed-dependency O capability and dedicated group; never infer opt-in, and omit its key when declined.
4. Show the exact minimal `pyproject.toml` patch and write only after confirmation and write authorization. No file exists: offer a minimal new file or explicitly confirmed temporary settings, never silently create it. Read-only callers need separate authorization for this mutation phase.
5. If O is enabled, show/use the project-native baseline install command and rerun auto discovery; otherwise retain bundled fallback without installs. Finish onboarding before returning to `write`/`develop`/`repair` test edits. A read-only handoff instead finishes only its temporary-policy path.

The scan never imports/starts applications, runs project commands/tests/infrastructure, reads secrets, contacts systems, or writes project files. Confirmation of policy does not bypass host permissions or dependency opt-in.
