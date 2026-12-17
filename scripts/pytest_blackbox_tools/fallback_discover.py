"""Stdlib-first fallback scanner for pytest-blackbox onboarding."""

from __future__ import annotations

import ast
import json
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from .models import Policy

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:
    try:
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]


IGNORED_PARTS = {
    ".git",
    ".hg",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "node_modules",
    "site-packages",
    "venv",
}

SENSITIVE_PYTHON_NAMES = {
    "credentials.py",
    "keys.py",
    "private_keys.py",
    "secrets.py",
    "tokens.py",
}


def safe_paths(root: Path, pattern: str) -> Iterator[Path]:
    for path in root.rglob(pattern):
        if not any(part in IGNORED_PARTS for part in path.parts):
            yield path


def find_pyprojects(root: Path) -> tuple[Path | None, list[Path]]:
    direct = root / "pyproject.toml"
    owner: Path | None = direct if direct.is_file() else None
    if owner is None and not (root / ".git").exists():
        for parent in root.parents:
            candidate = parent / "pyproject.toml"
            if candidate.is_file():
                owner = candidate
                break
            if (parent / ".git").exists():
                break
    nested = sorted(
        path for path in safe_paths(root, "pyproject.toml") if path != owner
    )
    return owner, nested


def read_pyproject(path: Path | None) -> tuple[dict[str, Any], str | None]:
    if path is None:
        return {}, None
    if tomllib is None:
        return {}, "TOML parser unavailable; run with Python 3.11+ or install tomli"
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")), None
    except (OSError, UnicodeError, ValueError) as error:
        return {}, str(error)


def dependency_names(data: Mapping[str, Any]) -> set[str]:
    names: set[str] = set()

    def add_value(value: object) -> None:
        if not isinstance(value, str):
            return
        token = value.split(";", 1)[0].strip().split("[", 1)[0]
        token = token.replace("_", "-")
        for marker in (" ", "<", ">", "=", "!", "~"):
            token = token.split(marker, 1)[0]
        if token:
            names.add(token.lower())

    project = data.get("project", {})
    if isinstance(project, Mapping):
        for value in project.get("dependencies", []):
            add_value(value)
        optional = project.get("optional-dependencies", {})
        if isinstance(optional, Mapping):
            for values in optional.values():
                if isinstance(values, list):
                    for value in values:
                        add_value(value)

    groups = data.get("dependency-groups", {})
    if isinstance(groups, Mapping):
        for values in groups.values():
            if isinstance(values, list):
                for value in values:
                    add_value(value)

    poetry = (
        data.get("tool", {}).get("poetry", {})
        if isinstance(data.get("tool"), Mapping)
        else {}
    )
    if isinstance(poetry, Mapping):
        for section_name in ("dependencies", "dev-dependencies"):
            section = poetry.get(section_name, {})
            if isinstance(section, Mapping):
                names.update(str(name).replace("_", "-").lower() for name in section)
        poetry_groups = poetry.get("group", {})
        if isinstance(poetry_groups, Mapping):
            for group in poetry_groups.values():
                if not isinstance(group, Mapping):
                    continue
                section = group.get("dependencies", {})
                if isinstance(section, Mapping):
                    names.update(
                        str(name).replace("_", "-").lower() for name in section
                    )

    tool = data.get("tool", {})
    pdm = tool.get("pdm", {}) if isinstance(tool, Mapping) else {}
    if isinstance(pdm, Mapping):
        pdm_groups = pdm.get("dev-dependencies", {})
        if isinstance(pdm_groups, Mapping):
            for values in pdm_groups.values():
                if isinstance(values, list):
                    for value in values:
                        add_value(value)
    return names


def dependency_group_names(data: Mapping[str, Any]) -> list[str]:
    names: set[str] = set()

    groups = data.get("dependency-groups", {})
    if isinstance(groups, Mapping):
        names.update(str(name) for name in groups)

    tool = data.get("tool", {})
    if not isinstance(tool, Mapping):
        return sorted(names)

    poetry = tool.get("poetry", {})
    if isinstance(poetry, Mapping):
        poetry_groups = poetry.get("group", {})
        if isinstance(poetry_groups, Mapping):
            names.update(str(name) for name in poetry_groups)
        if isinstance(poetry.get("dev-dependencies"), Mapping):
            names.add("dev")

    pdm = tool.get("pdm", {})
    if isinstance(pdm, Mapping):
        pdm_groups = pdm.get("dev-dependencies", {})
        if isinstance(pdm_groups, Mapping):
            names.update(str(name) for name in pdm_groups)

    return sorted(names)


def package_manager_names(root: Path, data: Mapping[str, Any]) -> list[str]:
    names: set[str] = set()
    tool = data.get("tool", {})
    if (root / "uv.lock").is_file() or isinstance(tool, Mapping) and "uv" in tool:
        names.add("uv")
    if (root / "poetry.lock").is_file() or (
        isinstance(tool, Mapping) and "poetry" in tool
    ):
        names.add("poetry")
    if (root / "pdm.lock").is_file() or isinstance(tool, Mapping) and "pdm" in tool:
        names.add("pdm")
    if (root / "pixi.lock").is_file() or isinstance(tool, Mapping) and "pixi" in tool:
        names.add("pixi")
    return sorted(names)


def python_facts(root: Path) -> tuple[Counter[str], int, bool, tuple[str, ...]]:
    imports: Counter[str] = Counter()
    async_defs = 0
    compose_literal = False
    parse_failures: list[str] = []
    for path in safe_paths(root, "*.py"):
        if path.name.lower() in SENSITIVE_PYTHON_NAMES:
            continue
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except (OSError, UnicodeError, SyntaxError):
            parse_failures.append(str(path.relative_to(root)))
            continue
        compose_literal = compose_literal or "docker compose" in source.lower()
        for node in ast.walk(tree):
            if isinstance(node, ast.AsyncFunctionDef):
                async_defs += 1
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports[alias.name.split(".", 1)[0]] += 1
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports[node.module.split(".", 1)[0]] += 1
    return imports, async_defs, compose_literal, tuple(parse_failures)


def layout_facts(root: Path) -> dict[str, Any]:
    tests = root / "tests"
    if not tests.is_dir():
        return {
            "tests_present": False,
            "suggested": "standard",
            "reason": "new suite",
        }
    test_files = sorted(safe_paths(tests, "test_*.py"))
    nonstandard: list[str] = []
    for path in test_files:
        directories = path.relative_to(tests).parts[:-1]
        if directories == ("test_health",):
            continue
        if not 2 <= len(directories) <= 3 or any(
            not part.startswith("test_") for part in directories
        ):
            nonstandard.append(str(path.relative_to(root)))
    suggested = "preserve" if test_files and nonstandard else "standard"
    return {
        "tests_present": True,
        "test_file_count": len(test_files),
        "nonstandard_examples": nonstandard[:10],
        "suggested": suggested,
        "reason": (
            "existing layout differs from the standard hierarchy"
            if suggested == "preserve"
            else "existing layout matches the standard hierarchy"
        ),
    }


def choose_generator(dependencies: set[str], imports: Counter[str]) -> tuple[str, str]:
    candidates = (
        ("faker", "faker"),
        ("polyfactory", "polyfactory"),
        ("factory-boy", "factory_boy"),
    )
    for dependency, module in candidates:
        if dependency in dependencies or imports[module]:
            return dependency, "high"
    return "faker", "default"


def discover(root: Path) -> dict[str, Any]:
    owner, nested = find_pyprojects(root)
    pyproject, pyproject_error = read_pyproject(owner)
    dependencies = dependency_names(pyproject)
    dependency_groups = dependency_group_names(pyproject)
    package_managers = package_manager_names(owner.parent if owner else root, pyproject)
    imports, async_defs, compose_literal, parse_failures = python_facts(root)
    layout = layout_facts(root)
    tool = pyproject.get("tool")
    configured = isinstance(tool, Mapping) and "pytest-blackbox" in tool
    policy_errors: list[str] = []
    effective = Policy()
    if configured:
        from .fallback_audit import load_policy

        effective, policy_errors = load_policy(root)
    raw_policy = (
        tool.get("pytest-blackbox") if configured and isinstance(tool, Mapping) else {}
    )
    policy = raw_policy if isinstance(raw_policy, Mapping) else {}
    configured_dependency_group = policy.get("dependency_group")
    managed_dependency_group = (
        configured_dependency_group.strip()
        if isinstance(configured_dependency_group, str)
        and configured_dependency_group.strip()
        else None
    )
    generator, generator_confidence = choose_generator(dependencies, imports)
    testcontainers = "testcontainers" in dependencies or bool(imports["testcontainers"])
    interceptors = [
        module
        for module in ("aioresponses", "requests_mock", "responses", "respx")
        if module.replace("_", "-") in dependencies or imports[module]
    ]
    proposal = {
        "config_version": 1,
        "target": effective.target,
        "state_access": effective.state_access,
        "layout": layout["suggested"],
        "prefer_test_classes": True,
        "test_concurrency": False,
        "infrastructure": "existing-services",
        "compose_lifecycle": "enabled" if compose_literal else "disabled",
        "external_services": "intercept",
        "generators_backend": generator,
    }
    if configured and not policy_errors:
        for key in tuple(proposal):
            if key in policy:
                proposal[key] = policy[key]
        if managed_dependency_group is not None:
            proposal["dependency_group"] = managed_dependency_group
        if isinstance(policy.get("coverage"), list):
            proposal["coverage"] = policy["coverage"]
    scan_errors: list[str] = []
    if parse_failures:
        examples = ", ".join(parse_failures[:10])
        remainder = len(parse_failures) - 10
        suffix = f" and {remainder} more" if remainder > 0 else ""
        scan_errors.append(
            f"{len(parse_failures)} Python file(s) could not be parsed: "
            f"{examples}{suffix}; rerun discovery with an interpreter that supports "
            "the project's Python syntax"
        )
    rendered_proposal: dict[str, object] | None = proposal
    if pyproject_error or (configured and policy_errors) or scan_errors:
        rendered_proposal = None
    return {
        "project_root": str(root),
        "pyproject": str(owner) if owner else None,
        "pyproject_error": pyproject_error,
        "nested_pyprojects": [str(path) for path in nested[:20]],
        "configured": configured,
        "policy_errors": policy_errors,
        "scan_errors": scan_errors,
        "facts": {
            "layout": layout,
            "async_functions": async_defs,
            "runtime": "async-capable" if async_defs else "sync-only-observed",
            "python_parse_failures": len(parse_failures),
            "python_parse_failure_examples": list(parse_failures[:10]),
            "sqlalchemy": "sqlalchemy" in dependencies or bool(imports["sqlalchemy"]),
            "http_clients": [
                name
                for name in ("aiohttp", "httpx", "requests")
                if name in dependencies or imports[name]
            ],
            "testcontainers": testcontainers,
            "external_interceptors": interceptors,
            "docker_compose_literal": compose_literal,
            "generator_backend_evidence": {
                "value": generator,
                "confidence": generator_confidence,
            },
            "dependency_groups": dependency_groups,
            "package_managers": package_managers,
        },
        "proposal": rendered_proposal,
        "proposal_blocked": bool(
            pyproject_error or (configured and policy_errors) or scan_errors
        ),
        "optional_capabilities": {
            "managed_dependencies": {
                "config_key": "dependency_group",
                "suggested_value": managed_dependency_group or "dev-ai",
                "enabled": managed_dependency_group is not None,
            }
        },
        "manual_confirmation": [
            "nearest pyproject ownership when nested_pyprojects contains another candidate",
            (
                "isolated external target, public protocols, reset and downstream containment"
                if effective.target == "external"
                else "external characterization requires explicit target opt-in"
            ),
            (
                "public prerequisites and contractual outputs only; no private state access"
                if effective.state_access == "public"
                else "authorized isolated state repositories and cleanup"
            ),
            "infrastructure provider availability and protocol compatibility",
            "generalized policy-scopable coverage registry, including operator SSR",
            (
                "whether observed Testcontainers usage provisions internal services, "
                "external mock servers, both, or neither"
            ),
            (
                "whether external integrations should use interception, Testcontainers "
                "mock servers, or mixed mode with one stable backend per integration"
            ),
            "whether an observed Compose mode is intentional",
            *(
                ["whether concurrency contract tests are enabled (default: false)"]
                if not configured or "test_concurrency" not in policy
                else []
            ),
            *(
                [
                    (
                        "whether pytest-blackbox may install its enhanced toolchain "
                        "in a dedicated group (suggested: dev-ai)"
                    )
                ]
                if managed_dependency_group is None
                else []
            ),
        ],
    }


def toml_proposal(proposal: Mapping[str, object]) -> str:
    lines = ["[tool.pytest-blackbox]"]
    for key, value in proposal.items():
        if key == "coverage":
            continue
        rendered = str(value).lower() if isinstance(value, bool) else json.dumps(value)
        lines.append(f"{key} = {rendered}")
    coverage = proposal.get("coverage", [])
    if isinstance(coverage, list):
        for rule in coverage:
            if not isinstance(rule, Mapping):
                continue
            lines.append("")
            lines.append("[[tool.pytest-blackbox.coverage]]")
            for key in ("selector", "decision", "rationale"):
                value = rule.get(key)
                if isinstance(value, str):
                    lines.append(f"{key} = {json.dumps(value)}")
    return "\n".join(lines)
