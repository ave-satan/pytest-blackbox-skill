"""Boundary regressions for the bundled checker engine, not application tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from shutil import copy2
from unittest.mock import patch

from pytest_blackbox_tools.models import CheckResult
from pytest_blackbox_tools.output import render_concise, render_json
from pytest_blackbox_tools.runner import run_checks


def evaluate_temporary_policy(scratch: Path, config: str) -> None:
    root = scratch / "unconfigured"
    tests = root / "tests"
    tests.mkdir(parents=True)
    (tests / "support.py").write_text("VALUE = 1\n", encoding="utf-8")
    owner = root / "pyproject.toml"
    policy = scratch / "temporary.toml"
    valid = config + 'target = "external"\nstate_access = "public"\n'
    valid = valid.replace("test_concurrency = false", "test_concurrency = true")

    def snapshot() -> dict[Path, bytes | None]:
        return {
            path: path.read_bytes() if path.is_file() else None
            for path in (*root.rglob("*"), policy)
        }

    for command in ("lint", "audit"):
        for persisted, temporary, scope, error in (
            ("[project]\nname = 'example'\n", valid, "tests", None),
            ("", valid, "tests/missing", "SCOPE001"),
            ("", valid + 'dependency_group = "dev-ai"\n', "tests", "CFG001"),
            ("", valid.replace('"public"', '"mixed"'), "tests", "CFG001"),
            ("", "[invalid", "tests", "CFG001"),
            ("", "config_version = 1", "tests", "CFG001"),
            (config, valid, "tests", "CFG001"),
            ("[tool.pytest-blackbox]\n", valid, "tests", "CFG001"),
        ):
            owner.write_text(persisted, encoding="utf-8")
            policy.write_text(temporary, encoding="utf-8")
            before = snapshot()
            run = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name(f"{command}_suite.py")),
                    str(root),
                    "--temporary-policy",
                    str(policy),
                    "--scope",
                    scope,
                    "--output-format",
                    "json",
                ],
                capture_output=True,
                check=False,
                text=True,
                timeout=30,
            )
            assert snapshot() == before, (
                command,
                "unexpected project or policy change",
            )
            assert run.returncode == int(error is not None), (run.stdout, run.stderr)
            report = json.loads(run.stdout)
            assert [(d["code"], d["severity"]) for d in report["diagnostics"]] == (
                [(error, "ERROR")] if error else []
            ), report
            if not error:
                assert report["mode"] == "fallback", report
                codes = {d["code"] for d in report["semantic"]}
                assert ("SEM007" in codes) == (command == "audit"), report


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

    if case is None:
        evaluate_temporary_policy(
            scratch, (fixture / "pyproject.toml").read_text(encoding="utf-8")
        )
        root = project("ambiguous-parametrization")
        (root / "tests" / "test_rows.py").write_text(
            """import pytest
ROWS = [1]
class TestOne:
    ROWS = [pytest.param(2, id="two")]
    @pytest.mark.parametrize("value", ROWS)
    def test_shadow(self, value):
        assert value

CASES = []
if include:
    CASES.extend([1])
@pytest.mark.parametrize("value", CASES)
def test_conditional(value):
    assert value

@pytest.mark.parametrize("value", [*make_rows()])
def test_dynamic_rows(value):
    assert value

@pytest.mark.parametrize("value", [1], ids=[*make_ids()])
def test_dynamic_ids(value):
    assert value
""",
            encoding="utf-8",
        )
        ambiguous = check(root, semantic=True)
        assert not any(d.code.startswith("PAR") for d in ambiguous.diagnostics), (
            ambiguous.diagnostics
        )
        assert [
            (d.line, d.code) for d in ambiguous.semantic if d.code.startswith("PAR")
        ] == [(5, "PAR001"), (12, "PAR001"), (16, "PAR001"), (20, "PAR006")], (
            ambiguous.semantic
        )

        root = project("policy-context")
        tests = root / "tests"
        (tests / "test_values.py").write_text(
            """import pytest
ROWS = (pytest.param(1, id="one"),)
MORE = (*ROWS, pytest.param(2, id="two"))
@pytest.mark.parametrize("value", ROWS + MORE)
def test_values(value):  # noqa: AST002 compare both fields
    assert payload["a"] == value
    assert payload["b"] == value

@pytest.mark.parametrize("value", make_rows())
def test_transport(value):
    assert actual.status_code == 200
    assert actual.headers["type"] == "json"
    assert actual.json()["a"] == value
    assert actual.json()["a"] != 0

BAD = [1]  # noqa: PAR004 cannot excuse errors
@pytest.mark.parametrize("value", BAD)
def test_bad(value):
    assert value

def test_replay(client):
    client.post("/")
    client.post("/")  # noqa: CALL002 HTTP429 replay
""",
            encoding="utf-8",
        )
        environment = tests / "environment"
        environment.mkdir()
        (environment / "relay.py").write_text(
            """import asyncio
def main():
    asyncio.run(serve())
    loop.run_until_complete(cleanup())
if __name__ == "__main__":
    main()
""",
            encoding="utf-8",
        )
        (environment / "worker.py").write_text(
            """import asyncio
def main():
    asyncio.run(work())
def helper():
    main()
if __name__ == "__main__":
    main()
""",
            encoding="utf-8",
        )
        (environment / "compose.py").write_text(
            """from subprocess import run as invoke
def setup():
    invoke(["docker", "compose", "up", "-d"], check=True)  # noqa: ENV002 wrong line
    invoke(["docker", "compose", "exec", "app", "sh"], check=True)  # noqa: ENV002
    invoke(["docker", "compose", "down"], shell=True)  # noqa: ENV002, ENV003 multiple
    invoke(["other", "# noqa: ENV002 inside string"], check=True)
    invoke(command, check=True)  # noqa: CALL002 wrong code
    invoke(command, check=True)  # noqa: ENV002 unsafe\x1b[2J
""",
            encoding="utf-8",
        )
        (tests / "types.py").write_text(
            "from subprocess import PIPE\n", encoding="utf-8"
        )
        disabled = check(root)
        assert Counter(
            d.code for d in disabled.diagnostics if d.code in {"ENV002", "ENV003"}
        ) == {
            "ENV002": 3,
            "ENV003": 3,
        }, disabled.diagnostics
        assert [(d.line, d.code) for d in disabled.annotated] == [
            (3, "ENV002"),
            (5, "AST002"),
        ]
        (root / "pyproject.toml").write_text(
            config.replace(
                'compose_lifecycle = "disabled"', 'compose_lifecycle = "enabled"'
            ),
            encoding="utf-8",
        )
        enabled = check(root, semantic=True)
        assert [
            (d.line, d.code) for d in enabled.semantic if d.code in {"PAR001", "ENV002"}
        ] == [
            (7, "ENV002"),
            (8, "ENV002"),
            (9, "PAR001"),
        ], enabled.semantic
        assert [
            (Path(d.path).name, d.line, d.code, d.severity)
            for d in enabled.diagnostics
            if d.code
            in {
                "AST002",
                "PAR001",
                "PAR004",
                "ENV002",
                "ENV003",
                "LOOP001",
                "LOOP002",
                "TID251",
                "TOOL002",
            }
        ] == [
            ("compose.py", 4, "ENV002", "WARNING"),
            ("compose.py", 5, "ENV002", "WARNING"),
            ("compose.py", 6, "ENV002", "WARNING"),
            ("worker.py", 3, "LOOP001", "ERROR"),
            ("test_values.py", 16, "PAR004", "ERROR"),
        ], enabled.diagnostics
        for result, manual in (
            (enabled, [(23, "CALL002", "HTTP429 replay")]),
            (check(root), []),
        ):
            report = json.loads(render_json(result))
            assert "\x1b" not in render_concise(result)
            assert report["summary"]["warnings"] == 3, report["summary"]
            assert report["summary"]["annotated"] == 1 + len(manual)
            assert [
                (item["line"], item["code"], item["noqa_reason"])
                for item in report["annotated"]
            ] == [(5, "AST002", "compare both fields"), *manual], report
            assert "AST002" not in render_concise(result)
            assert "CALL002" not in render_concise(result)

        root = project("inline-decisions")
        target = root / "tests" / "test_replay.py"
        source = """def test_replay(client):  # noqa: AST002 compare both fields
    client.post("/")  # noqa: SEM001 reviewed this case
    client.post("/")  # noqa: CALL002 contractual replay
    assert payload["a"] == 1
    assert payload["b"] == 2
"""
        target.write_text(source, encoding="utf-8")
        reviewed = check(root, semantic=True)
        report = json.loads(render_json(reviewed))
        assert report["diagnostics"] == [], report
        assert any(item["code"] == "SEM001" for item in report["semantic"])
        summary = report["summary"]
        assert summary["checklist"] == summary["semantic"] == len(report["semantic"])
        assert summary["local_review"] == 0 and summary["annotated"] == 2
        assert "0 local review task(s)" in render_concise(reviewed)
        for content, expected in ((source, 0), (source.replace("noqa:", "note:"), 1)):
            target.write_text(content, encoding="utf-8")
            run = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).with_name("audit_suite.py")),
                    str(root),
                    "--mode",
                    mode,
                    "--strict",
                    "--output-format",
                    "json",
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            assert run.returncode == expected, (run.stdout, run.stderr)
            summary = json.loads(run.stdout)["summary"]
            assert summary["warnings"] == summary["local_review"] == expected, summary

    if mode == "enhanced" and case in (None, "ruff-isolation"):
        root = project("ruff-isolation")
        # Exercise installed distribution metadata, not the project's declarations.
        metadata = scratch / "ruff-0.17.0.dist-info"
        metadata.mkdir()
        (metadata / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: ruff\nVersion: 0.17.0\n", encoding="utf-8"
        )
        with patch.object(sys, "path", [str(scratch), *sys.path]):
            incompatible = check(root, "enhanced")
            assert incompatible.mode == "fallback", incompatible
            assert [(d.code, d.severity) for d in incompatible.diagnostics] == [
                ("TOOL001", "ERROR")
            ], incompatible.diagnostics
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
        root = project("websocket/messaging")
        for directory in ("ordinary", "messaging", "websocket"):
            scope = Path("tests") / directory
            (root / scope).mkdir()
            (root / scope / "support.py").write_text(
                "async def read(queue):\n"
                "    await queue.wait_for()\n"
                "    await queue.get(fail=False)\n",
                encoding="utf-8",
            )
            result = check(root, scopes=(scope,), semantic=True)
            assert [(d.line, d.code) for d in result.diagnostics] == (
                [(2, "WAIT002"), (3, "WAIT003")] if directory == "messaging" else []
            ), (scope, result.diagnostics)
            assert {d.code for d in result.semantic} & {"SEM005", "SEM009"} == {
                "ordinary": set(),
                "messaging": {"SEM009"},
                "websocket": {"SEM005"},
            }[directory], (scope, result.semantic)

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
        for selected, expected in (
            (root / "tests" / "a", {"SEM003", "SEM004", "SEM008", "SEM009"}),
            (nested, {"SEM004", "SEM008", "SEM009"}),
            (nested / "support.py", {"SEM004"}),
        ):
            result = check(root, scopes=(selected.relative_to(root),), semantic=True)
            actual = {d.code for d in result.semantic} & {
                "SEM003",
                "SEM004",
                "SEM008",
                "SEM009",
            }
            assert actual == expected, (selected, actual, expected)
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

    if case is None:
        root = project("private-owner")
        (root / "tests" / "support.py").write_text(
            """class Client:
    @staticmethod
    def _value():
        return 42

    def read(self):
        return Client._value()

class Consumer:
    def read(self):
        return Client._value()
""",
            encoding="utf-8",
        )
        result = check(root)
        assert [(d.line, d.code) for d in result.diagnostics] == [(11, "ENC001")], (
            result.diagnostics
        )
