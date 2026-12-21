---
name: discover
description: Onboard or refresh pytest-blackbox policy for a Python project. Use when project configuration is missing, the user asks to connect pytest-blackbox, or project-wide testing choices need rediscovery. Do not use for ordinary test writing, repair, review, or audit in an already configured project.
---

# Discover Pytest Blackbox

Choose the caller's mode **before scanning**. Inspect the nearest owning `pyproject.toml` for `[tool.pytest-blackbox]`. Resolve ambiguous [monorepo ownership](../../references/configuration.md#mature-suites-and-monorepos) before proceeding. Invalid policy always fails closed. Propose only the exact minimal repair of invalid keys or rules and preserve valid choices. Never substitute defaults or temporary policy for invalid policy.

- **Default lint** with missing policy goes directly to [lint](../lint/SKILL.md) without discovery, questions, configuration writes or installs.
- **Review or audit assessment** with missing policy uses [read-only discovery](../../references/configuration.md#read-only-discovery) and only the applicable decision sections below. No project edits or installation offers.
- **Requested onboarding, refresh or authorized test edits** require the complete [shared policy](../../core/POLICY.md) and [configuration reference](../../references/configuration.md) before discovery. Finish confirmed onboarding before test edits, including [full audit corrections](../../references/resolution.md#authority). A read-only handoff requires separate authorization for persistent writes or installs. Policy confirmation never grants host permissions or dependency consent.

## Safe scan

Before scanning read [read-only discovery](../../references/configuration.md#read-only-discovery). Never read secrets, import or start applications, run project commands, tests or infrastructure, contact systems or write project files. Run `../../scripts/discover_project.py <project-root>` with Python 3.11+ capable of parsing the project's syntax. Stop on unparseable source and rerun with a compatible interpreter before proposing choices. Treat evidence as a proposal and disclose uncertainties.

Resolve only material decisions. Consult [configuration](../../references/configuration.md#configuration) for affected defaults such as concurrency and [coverage registry](../../references/configuration.md#coverage-registry) for generalized surfaces, including internal operator SSR depth and business workflows when `focused`.
For onboarding or when material to assessment, confirm the [target and effective state access](../../references/configuration.md#external-targets) together. Preserve explicit choices on refresh; omission means in-process for target and a target-dependent default for access. Recalculate omitted access after any target change before showing the patch. Never carry a proposed direct default into external mode without explicit consent. For explicit [external characterization](../../references/configuration.md#external-targets), confirm the isolated public boundary and lifecycle without contacting it. Do not infer this choice from Compose or enable Compose as a side effect.

**Assessment ends here.** Confirm temporary decisions explicitly for this task, apply and clean them up as described in [read-only discovery](../../references/configuration.md#read-only-discovery). Report missing policy and limitations, including any CLI defaults requiring manual reconciliation. Return without requiring persistent onboarding.

## Onboarding and refresh only

1. Number questions sequentially. First onboarding explicitly confirms concurrency (recommend `false`). Refresh preserves valid choices and asks only when absent or contradicted. Confirm applicable SSR choices above. Ask once about the managed-dependency O capability and dedicated group. Never infer opt-in and omit its key when declined.
2. Show the exact minimal `pyproject.toml` patch and write only after confirmation and write authorization. If no file exists, offer a minimal new file or explicitly confirmed temporary settings. Never silently create it.
3. If O is enabled, read [running checks](../../references/tooling.md#running-checks) and the [baseline](../../references/tooling.md#baseline-enhanced-toolchain) before installation. Show and use the project-native baseline install command and rerun auto discovery. Otherwise retain bundled fallback without installs.
