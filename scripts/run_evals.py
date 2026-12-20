"""Run deterministic Pytest Blackbox regression evaluations."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from itertools import product
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory

from engine_evals import evaluate_engine
from pytest_blackbox_tools.discover_cli import discover
from pytest_blackbox_tools.fallback_audit import load_policy
from pytest_blackbox_tools.models import CheckResult
from pytest_blackbox_tools.runner import run_checks


def project_config(project: Path, mode: str) -> str:
    source = (project / "pyproject.toml").read_text(encoding="utf-8")
    if mode == "enhanced":
        source = source.replace(
            "config_version = 1",
            'config_version = 1\ndependency_group = "dev-ai"',
            1,
        )
        source += (
            '\n[dependency-groups]\ndev-ai = ["ruff>=0.16,<0.17", '
            '"packaging>=24", "pathspec>=0.12", "tomlkit>=0.13"]\n'
        )
    return source


def evaluate_target(projects: Path, scratch: Path, mode: str) -> None:
    root = scratch / "target"
    root.mkdir()
    config = project_config(projects / "layout-checks", mode)
    for setting, expected, access in (
        ("", "in-process", "direct"),
        ('target = "in-process"', "in-process", "direct"),
        ('target = "external"', "external", "public"),
        ('state_access = "public"', "in-process", "public"),
        ('target = "in-process"\nstate_access = "direct"', "in-process", "direct"),
        ('target = "in-process"\nstate_access = "public"', "in-process", "public"),
        ('target = "external"\nstate_access = "direct"', "external", "direct"),
        ('target = "external"\nstate_access = "public"', "external", "public"),
        ('target = "remote"', None, None),
        ('target = ["external"]', None, None),
        ('state_access = "mixed"', None, None),
        ('target = "external"\nstate_access = ["direct"]', None, None),
    ):
        source = config.replace("config_version = 1", f"config_version = 1\n{setting}")
        (root / "pyproject.toml").write_text(source, encoding="utf-8")
        result, status = discover(root, mode)
        policy, errors = load_policy(root)
        if expected is None:
            assert status == 2 and result["proposal"] is None, result
            key = "state_access" if "state_access" in setting else "target"
            assert any(key in error for error in errors), errors
        else:
            assert status == 0 and not errors, result
            assert result["proposal"]["target"] == expected, result
            assert policy.target == expected, policy
            assert policy.state_access == access, policy
            assert result["proposal"]["state_access"] == access, result
            assert result["proposal"]["compose_lifecycle"] == "disabled", result
            (root / "tests").mkdir(exist_ok=True)
            report = run_checks(root, requested_mode=mode, include_semantic=True)
            census = next(item for item in report.semantic if item.code == "SEM001")
            assert ("versioned public inventory" in census.message) == (
                expected == "external"
            ), census
            lifecycle = next(item for item in report.semantic if item.code == "SEM019")
            assert f"state_access={access}" in lifecycle.message, lifecycle
            assert ("per-case rollback" in lifecycle.message) == (
                expected == "in-process"
            ), lifecycle
            assert ("committed" in lifecycle.message) == (
                expected == "external" and access == "direct"
            ), lifecycle

    for target, access, concurrency in product(
        ("in-process", "external"), ("direct", "public"), (False, True)
    ):
        for layout, classes, compose, services, infra, generators, group in product(
            ("standard", "preserve"),
            (False, True),
            ("enabled", "disabled"),
            ("intercept", "testcontainers", "mixed"),
            ("existing-services", "embedded", "testcontainers"),
            ("faker", "mimesis"),
            (None, "dev-ai"),
        ):
            settings = {
                "target": target,
                "state_access": access,
                "test_concurrency": concurrency,
                "layout": layout,
                "prefer_test_classes": classes,
                "compose_lifecycle": compose,
                "external_services": services,
                "infrastructure": infra,
                "generators_backend": generators,
                "dependency_group": group,
            }
            source = "[tool.pytest-blackbox]\nconfig_version = 1\n" + "".join(
                f"{key} = {json.dumps(value)}\n"
                for key, value in settings.items()
                if value is not None
            )
            (root / "pyproject.toml").write_text(source, encoding="utf-8")
            policy, errors = load_policy(root)
            assert not errors, (settings, errors)
            assert {key: getattr(policy, key) for key in settings} == settings, policy

        # Run the engine once per target/access/concurrency triple.
        source = config.replace(
            "config_version = 1",
            f'config_version = 1\ntarget = "{target}"\nstate_access = "{access}"',
        ).replace(
            "test_concurrency = false", f"test_concurrency = {json.dumps(concurrency)}"
        )
        (root / "pyproject.toml").write_text(source, encoding="utf-8")
        report = run_checks(root, requested_mode=mode, include_semantic=True)
        assert report.mode == mode and not report.diagnostics, report.diagnostics
        assert sum(d.code == "SEM007" for d in report.semantic) == int(concurrency), (
            source
        )


def evaluate_layout(projects: Path, scratch: Path, mode: str) -> None:
    fixture = projects / "layout-checks"
    root = scratch / "layout-checks"
    copytree(fixture, root)
    config = project_config(fixture, mode)
    (root / "pyproject.toml").write_text(config, encoding="utf-8")
    seed = fixture / "tests" / "test_api" / "test_component" / "test_contract.py"

    def copy_case(relative: str) -> str:
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(seed, target)
        return relative

    canonical = (
        "test_api",
        "test_api_v1",
        "test_api_internal_v2",
        "test_api_2",
        "test_jsonrpc",
        "test_jsonrpc_public",
        "test_cli",
        "test_jobs",
        "test_schedulers",
        "test_consumers",
        "test_workers",
        "test_health",
    )
    for surface in canonical:
        if surface == "test_health":
            copy_case("tests/test_health/test_readiness.py")
            copy_case("tests/test_health/test_liveness.py")
        else:
            copy_case(f"tests/{surface}/test_component/test_contract.py")
    # Domain operation/organization names are not inferred from category words.
    copy_case("tests/test_api/test_errors/test_contract.py")
    copy_case("tests/test_api/test_jobs/test_items/test_contract.py")

    unknown = (
        "test_functional",
        "test_ingress",
        "test_delivery",
        "test_http",
        "test_maintenance",
        "test_flow",
        "test_operations",
        "test_unit",
        "test_api_",
        "test_api__v1",
        "test_api_UPPER",
        "test_jsonrpc_",
        "test_jsonrpc__v2",
        "test_jsonrpc-V2",
        "test_cli_internal",
        "test_jobs_daily",
        "test_health_internal",
    )
    invalid_surfaces = {
        copy_case(f"tests/{surface}/test_component/test_contract.py")
        for surface in unknown
    }
    legacy_forbidden = {
        copy_case(f"tests/{surface}/test_component/test_contract.py")
        for surface in ("test_application", "test_infrastructure")
    }
    nested_health = {
        copy_case("tests/test_health/test_readiness/test_contract.py"),
        copy_case("tests/test_health/test_probes/test_startup/test_contract.py"),
    }
    invalid_depth = {
        copy_case("tests/test_contract.py"),
        copy_case("tests/test_jobs/test_contract.py"),
        copy_case("tests/test_api/test_a/test_b/test_c/test_contract.py"),
    }
    invalid_prefix = copy_case("tests/test_api/component/test_contract.py")

    def check(scopes: tuple[Path, ...] = ()) -> CheckResult:
        result = run_checks(
            root, requested_mode=mode, include_semantic=False, requested_scopes=scopes
        )
        assert result.mode == mode, result.diagnostics
        return result

    def diagnostics(result: CheckResult, code: str) -> Counter[tuple[str, int, str]]:
        return Counter(
            (finding.path, finding.line, finding.severity)
            for finding in result.diagnostics
            if finding.code == code
        )

    standard = check()
    assert diagnostics(standard, "STR008") == Counter(
        {(path, 1, "ERROR"): 1 for path in invalid_surfaces}
    ), standard.diagnostics
    assert diagnostics(standard, "STR009") == Counter(
        {(path, 1, "ERROR"): 1 for path in nested_health}
    ), standard.diagnostics
    assert diagnostics(standard, "STR004") == Counter(
        {(path, 1, "ERROR"): 1 for path in legacy_forbidden}
    ), standard.diagnostics
    assert diagnostics(standard, "STR005") == Counter(
        {(path, 1, "ERROR"): 1 for path in invalid_depth}
    ), standard.diagnostics
    assert diagnostics(standard, "STR006") == Counter(
        {(invalid_prefix, 1, "ERROR"): 1}
    ), standard.diagnostics
    selected = "tests/test_functional/test_component/test_contract.py"
    scoped = check((Path(selected),))
    assert diagnostics(scoped, "STR008") == Counter({(selected, 1, "ERROR"): 1}), (
        scoped.diagnostics
    )
    assert not diagnostics(scoped, "STR009"), scoped.diagnostics
    scoped_health = check((Path("tests/test_health"),))
    assert not diagnostics(scoped_health, "STR008"), scoped_health.diagnostics
    assert diagnostics(scoped_health, "STR009") == diagnostics(standard, "STR009"), (
        scoped_health.diagnostics
    )

    (root / "pyproject.toml").write_text(
        config.replace('layout = "standard"', 'layout = "preserve"'), encoding="utf-8"
    )
    preserved = check()
    assert not diagnostics(preserved, "STR008"), preserved.diagnostics
    assert not diagnostics(preserved, "STR009"), preserved.diagnostics

    # A missing policy uses the standard default, but remains onboarding advice.
    # It cannot opt into enhanced mode; an explicit request also reports TOOL004.
    (root / "pyproject.toml").write_text(
        "[project]\nname = 'layout-unconfigured'\nversion = '0'\n", encoding="utf-8"
    )
    unconfigured = run_checks(root, requested_mode=mode, include_semantic=False)
    assert unconfigured.mode == "fallback", unconfigured.diagnostics
    assert diagnostics(unconfigured, "TOOL004") == (
        Counter({("pyproject.toml", 1, "ERROR"): 1})
        if mode == "enhanced"
        else Counter()
    ), unconfigured.diagnostics
    assert diagnostics(unconfigured, "STR008") == Counter(
        {(path, 1, "WARNING"): 1 for path in invalid_surfaces}
    ), unconfigured.diagnostics
    assert diagnostics(unconfigured, "STR009") == Counter(
        {(path, 1, "WARNING"): 1 for path in nested_health}
    ), unconfigured.diagnostics

    collection_root = scratch / "collection-checks"
    collection_root.mkdir()
    cases = {
        "function.py": "tests/test_functional/test_thing/test_function.py",
        "camel.py": "tests/test_health/test_probe/test_camel.py",
        "class.py": "tests/test_delivery/test_thing/test_class.py",
        "module_disabled.py": "tests/test_functional/test_thing/test_disabled.py",
        "optouts.py": "tests/test_functional/test_thing/test_optouts.py",
        "custom_function.py": "tests/test_ingress/test_thing/check_function.py",
        "custom_class.py": "tests/test_ingress/test_thing/check_class.py",
    }
    for source, relative in cases.items():
        target = collection_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(fixture / "collection_cases" / source, target)

    def collection_check(options: str) -> CheckResult:
        (collection_root / "pyproject.toml").write_text(
            config + options, encoding="utf-8"
        )
        result = run_checks(
            collection_root, requested_mode=mode, include_semantic=False
        )
        assert result.mode == mode, result.diagnostics
        return result

    default_collection = collection_check("")
    assert diagnostics(default_collection, "STR008") == Counter(
        {
            (cases["function.py"], 1, "ERROR"): 1,
            (cases["class.py"], 1, "ERROR"): 1,
        }
    ), default_collection.diagnostics
    assert diagnostics(default_collection, "STR009") == Counter(
        {
            (cases["camel.py"], 1, "ERROR"): 1,
        }
    ), default_collection.diagnostics
    for patterns in (
        'python_functions = ["case_"]\npython_classes = ["Check"]\n',
        'python_functions = "case_*"\npython_classes = "Check*"\n',
    ):
        custom = collection_check(
            '\n[tool.pytest.ini_options]\npython_files = ["check_*.py"]\n' + patterns
        )
        assert diagnostics(custom, "STR008") == Counter(
            {
                (cases["custom_function.py"], 1, "ERROR"): 1,
                (cases["custom_class.py"], 1, "ERROR"): 1,
            }
        ), custom.diagnostics
        assert not diagnostics(custom, "STR009"), custom.diagnostics
    for options in (
        "python_functions = 7\n",
        'addopts = "-o python_functions=case"\n',
    ):
        ambiguous = collection_check("\n[tool.pytest.ini_options]\n" + options)
        assert not diagnostics(ambiguous, "STR008"), ambiguous.diagnostics
        assert not diagnostics(ambiguous, "STR009"), ambiguous.diagnostics
    (collection_root / "pytest.ini").write_text(
        "[pytest]\npython_files = check_*.py\n", encoding="utf-8"
    )
    competing = collection_check("")
    assert not diagnostics(competing, "STR008"), competing.diagnostics
    assert not diagnostics(competing, "STR009"), competing.diagnostics


def evaluate(projects: Path, scratch: Path, mode: str) -> None:
    roots: dict[str, Path] = {}
    for name in ("static-checks", "static-clean"):
        root = scratch / name
        copytree(projects / name, root)
        (root / "pyproject.toml").write_text(
            project_config(projects / name, mode), encoding="utf-8"
        )
        roots[name] = root

    def check(root: Path, scopes: tuple[Path, ...] = ()) -> CheckResult:
        result = run_checks(
            root,
            requested_mode=mode,
            include_semantic=False,
            requested_scopes=scopes,
        )
        assert result.mode == mode, (
            f"requested {mode}, got {result.mode}: {result.diagnostics}"
        )
        return result

    violated = check(roots["static-checks"])
    actual_codes = {finding.code for finding in violated.diagnostics}
    expected_codes = {
        "BOUND001",
        "FIX006",
        "LOOP003",
        "MIG001",
        "ORC001",
        "TIME002",
        "WAIT003",
    }
    assert expected_codes <= actual_codes, (
        f"missing expected diagnostics: {expected_codes - actual_codes}"
    )
    assert any(
        "remove this standalone" in finding.message
        and "without moving data-preservation" in finding.message
        for finding in violated.diagnostics
        if finding.code == "MIG001"
    ), "MIG001 must direct removal without moving assertions into fixtures"

    def locations(result: CheckResult, code: str) -> Counter[tuple[str, int]]:
        return Counter(
            (finding.path, finding.line)
            for finding in result.diagnostics
            if finding.code == code
        )

    loop_locations = Counter(
        {
            ("pyproject.toml", 1): 2,
            ("tests/test_api/test_loop_policy.py", 6): 1,
            ("tests/test_api/test_loop_policy.py", 11): 1,
            ("tests/test_api/test_loop_policy.py", 17): 1,
            ("tests/test_api/test_loop_policy.py", 22): 1,
            ("tests/test_api/test_module_loop.py", 3): 1,
        }
    )
    boundary_locations = Counter(
        {
            ("tests/test_api/bot.py", 8): 1,
            ("tests/test_api/bot.py", 16): 1,
            ("tests/test_api/bot.py", 21): 1,
        }
    )
    assert locations(violated, "LOOP003") == loop_locations, violated.diagnostics
    assert locations(violated, "BOUND001") == boundary_locations, violated.diagnostics
    fixture_ownership_locations = Counter(
        {
            ("tests/fixtures/bot.py", 9): 1,
            ("tests/fixtures/clock.py", 5): 1,
            ("tests/fixtures/helpers.py", 1): 1,
        }
    )
    assert locations(violated, "FIX006") == fixture_ownership_locations, (
        violated.diagnostics
    )
    assert all(
        finding.severity == "ERROR"
        for finding in violated.diagnostics
        if finding.code == "FIX006"
    )

    clean = check(roots["static-clean"])
    unexpected = expected_codes & {finding.code for finding in clean.diagnostics}
    assert not unexpected, f"unexpected diagnostics: {unexpected}"

    scoped = check(roots["static-checks"], (Path("tests/test_api/bot.py"),))
    assert locations(scoped, "BOUND001") == boundary_locations, scoped.diagnostics
    assert not locations(scoped, "FIX006"), scoped.diagnostics
    assert locations(scoped, "LOOP003") == Counter({("pyproject.toml", 1): 2}), (
        scoped.diagnostics
    )
    scoped = check(
        roots["static-checks"], (Path("tests/test_api/test_loop_policy.py"),)
    )
    assert not locations(scoped, "BOUND001"), scoped.diagnostics
    assert locations(scoped, "LOOP003") == Counter(
        {
            location: count
            for location, count in loop_locations.items()
            if location[0] != "tests/test_api/test_module_loop.py"
        }
    ), scoped.diagnostics

    scoped = check(roots["static-checks"], (Path("tests/fixtures"),))
    assert locations(scoped, "FIX006") == fixture_ownership_locations, (
        scoped.diagnostics
    )
    assert not locations(scoped, "BOUND001"), scoped.diagnostics

    # Non-session defaults alone do not prove an asyncio suite: isolate sync and
    # AnyIO fixtures/tests from the positive asyncio examples above.
    for name in ("policy_sync.py", "policy_anyio.py"):
        root = scratch / name.removesuffix(".py")
        (root / "tests").mkdir(parents=True)
        (root / "pyproject.toml").write_text(
            project_config(projects / "static-checks", mode), encoding="utf-8"
        )
        copy2(
            projects / "static-clean" / "tests" / "test_api" / name,
            root / "tests" / "test_policy.py",
        )
        result = check(root)
        assert not locations(result, "LOOP003"), result.diagnostics

    # A competing config makes test collection and TOML defaults inconclusive.
    # Explicit pytest-asyncio fixture ownership still remains provable.
    (roots["static-checks"] / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    competing = check(roots["static-checks"])
    assert locations(competing, "LOOP003") == Counter(
        {("tests/test_api/test_loop_policy.py", 17): 1}
    ), competing.diagnostics

    # Configuration may live above the audited subproject. Its diagnostics stay
    # global under --scope, unless an intermediate pytest config can override it.
    inherited = scratch / "inherited"
    nested_root = inherited / "services" / "app"
    (nested_root / "tests").mkdir(parents=True)
    (inherited / "pyproject.toml").write_text(
        project_config(projects / "static-checks", mode), encoding="utf-8"
    )
    copy2(
        projects / "static-clean" / "tests" / "test_api" / "test_loop_policy.py",
        nested_root / "tests" / "test_policy.py",
    )
    inherited_locations = Counter({(str(inherited / "pyproject.toml"), 1): 2})
    inherited_result = check(nested_root)
    assert locations(inherited_result, "LOOP003") == inherited_locations, (
        inherited_result.diagnostics
    )
    inherited_scoped = check(nested_root, (Path("tests/test_policy.py"),))
    assert locations(inherited_scoped, "LOOP003") == inherited_locations, (
        inherited_scoped.diagnostics
    )
    (inherited / "services" / "pytest.ini").write_text(
        "[pytest]\nasyncio_default_test_loop_scope = session\n"
        "asyncio_default_fixture_loop_scope = session\n",
        encoding="utf-8",
    )
    for scopes in ((), (Path("tests/test_policy.py"),)):
        intermediate = check(nested_root, scopes)
        assert not locations(intermediate, "LOOP003"), intermediate.diagnostics

    evaluate_target(projects, scratch, mode)
    evaluate_layout(projects, scratch, mode)
    evaluate_engine(
        projects, scratch, mode, project_config(projects / "engine-checks", mode)
    )
    expected_codes.update({"STR008", "STR009"})

    print(
        f"deterministic {mode} evaluations passed: " + ", ".join(sorted(expected_codes))
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("fallback", "enhanced"), default="fallback")
    parser.add_argument(
        "--engine-case",
        choices=("ruff-isolation", "ruff-parity", "collection", "semantic"),
    )
    args = parser.parse_args()
    if (
        args.engine_case in {"ruff-isolation", "ruff-parity"}
        and args.mode != "enhanced"
    ):
        parser.error(
            "Ruff engine cases require --mode enhanced and its installed toolchain"
        )
    projects = Path(__file__).resolve().parents[1] / "evals" / "projects"
    try:
        with TemporaryDirectory(prefix="pytest-blackbox-evals-") as directory:
            scratch = Path(directory).resolve()
            if args.engine_case:
                evaluate_engine(
                    projects,
                    scratch,
                    args.mode,
                    project_config(projects / "engine-checks", args.mode),
                    args.engine_case,
                )
            else:
                evaluate(projects, scratch, args.mode)
    except AssertionError as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
