"""Boundary regressions for the bundled checker engine, not application tests."""

from __future__ import annotations

import os
import subprocess
from collections import Counter
from pathlib import Path
from shutil import copy2
from unittest.mock import patch

from pytest_blackbox_tools.models import CheckResult
from pytest_blackbox_tools.runner import run_checks


def evaluate_engine(
    projects: Path, scratch: Path, mode: str, config: str, case: str | None = None
) -> None:
    fixture = projects / "engine-checks"

    def project(name: str) -> Path:
        root = scratch / name
        (root / "tests").mkdir(parents=True)
        (root / "pyproject.toml").write_text(config, encoding="utf-8")
        return root

    def check(
        root: Path,
        requested: str = mode,
        *,
        scopes: tuple[Path, ...] = (),
        semantic: bool = False,
    ) -> CheckResult:
        return run_checks(
            root,
            requested_mode=requested,
            include_semantic=semantic,
            requested_scopes=scopes,
        )

    if mode == "enhanced" and case in (None, "ruff-isolation"):
        root = project("ruff-isolation")
        copy2(fixture / "ruff.py", root / "ruff.py")
        copy2(fixture / "sleep.py", root / "tests" / "support.py")
        with patch.dict(
            os.environ,
            {"PYTHONPATH": str(root), "RUFF_OUTPUT_FILE": str(root / "output.json")},
        ):
            result = check(root, "enhanced")
        assert not (root / "executed.marker").exists(), (
            "enhanced checker executed project ruff.py"
        )
        assert not (root / "output.json").exists(), (
            "enhanced checker honored mutable Ruff output environment"
        )
        assert result.mode == "enhanced", result.diagnostics
        assert [(item.path, item.line, item.code) for item in result.diagnostics] == [
            ("tests/support.py", 5, "WAIT001")
        ], result.diagnostics
        assert not list(root.rglob(".ruff_cache")), (
            "read-only check wrote a project cache"
        )

    if case in (None, "ruff-parity"):
        root = project("ruff-parity")
        for relative in (
            "tests/policy.py",
            "tests/.hidden/support.py",
            "tests/ignored.py",
        ):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            copy2(fixture / "sleep.py", target)
        (root / ".ignore").write_text(
            "tests/.hidden/\ntests/ignored.py\n", encoding="utf-8"
        )
        (root / "tests" / "syntax.py").write_text("def broken(:\n", encoding="utf-8")
        fallback = check(root, "fallback")
        assert [(item.path, item.line, item.code) for item in fallback.diagnostics] == [
            ("tests/.hidden/support.py", 5, "WAIT001"),
            ("tests/ignored.py", 5, "WAIT001"),
            ("tests/policy.py", 5, "WAIT001"),
            ("tests/syntax.py", 1, "PY001"),
        ], fallback.diagnostics
        if mode == "enhanced":
            enhanced = check(root, "enhanced")
            assert enhanced.diagnostics == fallback.diagnostics, (
                fallback.diagnostics,
                enhanced.diagnostics,
            )
            for output, status in (
                ("not json", 0),
                ("{}", 0),
                ('[{"filename": 7}]', 1),
                ("[]", 2),
            ):
                completed = subprocess.CompletedProcess(
                    [], status, stdout=output, stderr=""
                )
                with patch(
                    "pytest_blackbox_tools.ruff_runner.subprocess.run",
                    return_value=completed,
                ):
                    result = check(root, "enhanced")
                assert (
                    tuple(item for item in result.diagnostics if item.code != "TOOL002")
                    == fallback.diagnostics
                ), result.diagnostics
                assert (
                    Counter(item.code for item in result.diagnostics)["TOOL002"] == 1
                ), result.diagnostics
            for error in (
                OSError("unavailable"),
                subprocess.TimeoutExpired("ruff", 60),
            ):
                with patch(
                    "pytest_blackbox_tools.ruff_runner.subprocess.run",
                    side_effect=error,
                ):
                    result = check(root, "enhanced")
                assert (
                    tuple(item for item in result.diagnostics if item.code != "TOOL002")
                    == fallback.diagnostics
                ), result.diagnostics
                assert (
                    Counter(item.code for item in result.diagnostics)["TOOL002"] == 1
                ), result.diagnostics
            scoped = check(root, "enhanced", scopes=(Path("tests/ignored.py"),))
            assert scoped.diagnostics == tuple(
                item for item in fallback.diagnostics if item.path == "tests/ignored.py"
            ), scoped.diagnostics

    if case in (None, "collection"):
        root = project("collection")
        (root / "pyproject.toml").write_text(
            config
            + '\n[tool.pytest.ini_options]\npython_functions = ["case_"]\npython_classes = ["Check"]\n',
            encoding="utf-8",
        )
        copy2(fixture / "custom.py", root / "tests" / "test_custom.py")
        copy2(fixture / "custom_class.py", root / "tests" / "test_class.py")
        copy2(fixture / "fixture_alias.py", root / "tests" / "test_fixture.py")
        custom = check(root)
        expected = [("tests/test_fixture.py", 1, "PT013")] if mode == "enhanced" else []
        assert [
            (item.path, item.line, item.code) for item in custom.diagnostics
        ] == expected, custom.diagnostics
        (root / "pyproject.toml").write_text(config, encoding="utf-8")
        copy2(fixture / "disabled.py", root / "tests" / "test_disabled.py")
        (root / "tests" / "test_custom.py").unlink()
        (root / "tests" / "test_class.py").unlink()
        (root / "tests" / "test_fixture.py").unlink()
        disabled = check(root)
        assert not disabled.diagnostics, disabled.diagnostics
        source = (fixture / "disabled.py").read_text(encoding="utf-8")
        (root / "tests" / "test_disabled.py").write_text(
            source.replace("__test__ = False", "__test__ = True"), encoding="utf-8"
        )
        active = check(root)
        assert [(item.path, item.line, item.code) for item in active.diagnostics] == [
            ("tests/test_disabled.py", 7, "MIG001")
        ], active.diagnostics
        (root / "tests" / "test_disabled.py").unlink()
        copy2(fixture / "helper.py", root / "tests" / "support.py")
        helper = check(root)
        assert [(item.path, item.line, item.code) for item in helper.diagnostics] == [
            ("tests/support.py", 1, "AST001")
        ], helper.diagnostics
        (root / "pyproject.toml").write_text(
            config + "\n[tool.pytest.ini_options]\npython_functions = 7\n",
            encoding="utf-8",
        )
        unknown = check(root)
        assert [(item.path, item.line, item.code) for item in unknown.diagnostics] == [
            ("tests/support.py", 1, "AST001")
        ], unknown.diagnostics
        (root / "tests" / "support.py").unlink()
        (root / "pyproject.toml").write_text(config, encoding="utf-8")
        copy2(fixture / "known_support.py", root / "tests" / "test_constructor.py")
        constructor_expected = [
            ("tests/test_constructor.py", 5, "AST001"),
            ("tests/test_constructor.py", 13, "AST001"),
        ]
        known_support = check(root)
        assert [
            (item.path, item.line, item.code) for item in known_support.diagnostics
        ] == constructor_expected, known_support.diagnostics
        (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        ambiguous_support = check(root)
        assert [
            (item.path, item.line, item.code) for item in ambiguous_support.diagnostics
        ] == constructor_expected, ambiguous_support.diagnostics
        copy2(fixture / "nested_helper.py", root / "tests" / "nested.py")
        copy2(fixture / "custom.py", root / "tests" / "test_possible.py")
        nested_support = check(root)
        assert [
            (item.path, item.line, item.code) for item in nested_support.diagnostics
        ] == [("tests/nested.py", 2, "AST001"), *constructor_expected], (
            nested_support.diagnostics
        )

    if case in (None, "semantic"):
        root = project("semantic")
        support = (
            projects / "layout-checks" / "tests" / "test_functional" / "helpers.py"
        )
        for owner in ("a", "b"):
            for surface in ("test_workers", "test_consumers", "test_schedulers"):
                directory = root / "tests" / owner / surface
                directory.mkdir(parents=True)
                copy2(support, directory / "support.py")
        nested = root / "tests" / "a" / "test_workers" / "test_workers"
        nested.mkdir()
        copy2(support, nested / "support.py")
        for surface, expected in (
            ("test_workers", {"SEM004", "SEM008", "SEM009"}),
            ("test_consumers", {"SEM004", "SEM008", "SEM009"}),
            ("test_schedulers", {"SEM003"}),
        ):
            for owner in ("a", "b"):
                relative = Path("tests") / owner / surface
                result = check(root, scopes=(relative,), semantic=True)
                assert not result.diagnostics, result.diagnostics
                actual = Counter(item.code for item in result.semantic)
                assert all(actual[code] == 1 for code in expected), (
                    relative,
                    result.semantic,
                )
                assert all(count == 1 for count in actual.values()), result.semantic
        outside = root / "tests" / "ordinary"
        outside.mkdir()
        copy2(support, outside / "support.py")
        unrelated = check(root, scopes=(Path("tests/ordinary"),), semantic=True)
        assert not (
            {"SEM003", "SEM004", "SEM008", "SEM009"}
            & {item.code for item in unrelated.semantic}
        ), unrelated.semantic
        complete = check(root, semantic=True)
        assert not complete.diagnostics, complete.diagnostics
        assert all(
            count == 1
            for count in Counter(item.code for item in complete.semantic).values()
        ), complete.semantic
