"""Run first-party Ruff rules and translate their JSON diagnostics."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .models import Finding

OVERLAPPING_FALLBACK_CODES = {"DB001", "LOOP001", "PY001", "TIME001", "WAIT001"}

_BANNED_APIS = {
    "anyio.sleep": "sleep is forbidden in tests",
    "asyncio.Runner": "manual event-loop creation is forbidden",
    "asyncio.new_event_loop": "multiple event loops are forbidden",
    "asyncio.run": "manual event-loop driving is forbidden",
    "asyncio.set_event_loop": "manual event-loop setup is forbidden",
    "asyncio.sleep": "sleep is forbidden in tests",
    "freezegun": "time freezing is forbidden",
    "sqlalchemy.ext.asyncio.AsyncSession": (
        "SQLAlchemy Session APIs are forbidden in test support"
    ),
    "sqlalchemy.ext.asyncio.async_sessionmaker": (
        "SQLAlchemy Session APIs are forbidden in test support"
    ),
    "sqlalchemy.orm.Session": "SQLAlchemy Session APIs are forbidden in test support",
    "sqlalchemy.orm.sessionmaker": (
        "SQLAlchemy Session APIs are forbidden in test support"
    ),
    "time.sleep": "sleep is forbidden in tests",
    "trio.sleep": "sleep is forbidden in tests",
}

_COMPATIBLE_PYTEST_RULES = (
    "PT006",
    "PT007",
    "PT009",
    "PT010",
    "PT011",
    "PT012",
    "PT013",
    "PT014",
    "PT015",
    "PT016",
    "PT017",
    "PT020",
    "PT021",
    "PT022",
    "PT024",
    "PT025",
    "PT026",
    "PT027",
    "PT028",
    "PT029",
    "PT030",
    "PT031",
)


def _config_text() -> str:
    selected = json.dumps([*_COMPATIBLE_PYTEST_RULES, "TID251"])
    lines = [
        "[lint]",
        f"select = {selected}",
        "",
        "[lint.flake8-tidy-imports.banned-api]",
    ]
    for name, message in _BANNED_APIS.items():
        lines.append(f"{json.dumps(name)} = {{ msg = {json.dumps(message)} }}")
    return "\n".join(lines) + "\n"


def run_ruff(root: Path, targets: tuple[Path, ...]) -> list[Finding]:
    files = sorted(
        {
            path.resolve()
            for target in targets
            for path in ([target] if target.is_file() else target.rglob("*.py"))
        }
    )
    if not files:
        return []
    environment = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith("RUFF_") and name not in {"PYTHONPATH", "PYTHONHOME"}
    }

    def failed(message: str) -> list[Finding]:
        return [Finding("pyproject.toml", 1, "ERROR", "TOOL002", message)]

    with TemporaryDirectory(prefix="pytest-blackbox-ruff-") as directory:
        config = Path(directory) / "ruff.toml"
        config.write_text(_config_text(), encoding="utf-8")
        try:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "ruff",
                    "check",
                    "--ignore-noqa",
                    "--no-respect-gitignore",
                    "--no-force-exclude",
                    "--no-cache",
                    "--no-fix",
                    "--config",
                    str(config),
                    "--output-format",
                    "json",
                    *(str(path) for path in files),
                ],
                cwd=directory,
                env=environment,
                check=False,
                capture_output=True,
                text=True,
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return failed(f"Ruff execution failed: {error}")
    if completed.returncode not in {0, 1}:
        detail = (completed.stderr or completed.stdout).strip()
        return failed(f"Ruff execution failed: {detail or 'unknown error'}")
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        return failed(f"Ruff returned invalid JSON: {error}")
    if not isinstance(payload, list) or (completed.returncode == 1 and not payload):
        return failed("Ruff returned an invalid diagnostic list")
    findings: list[Finding] = []
    for item in payload:
        if not isinstance(item, dict):
            return failed("Ruff returned a non-object diagnostic")
        location = item.get("location")
        if (
            not isinstance(item.get("filename"), str)
            or not isinstance(item.get("code"), str)
            or not item["code"]
            or not isinstance(item.get("message"), str)
            or not isinstance(location, dict)
            or any(
                type(location.get(key)) is not int or location[key] < 1
                for key in ("row", "column")
            )
        ):
            return failed("Ruff returned malformed diagnostic fields")
        filename = Path(item["filename"])
        if not filename.is_absolute() or filename.resolve() not in files:
            return failed("Ruff returned a diagnostic outside the requested files")
        try:
            path = str(filename.relative_to(root))
        except ValueError:
            path = str(filename)
        findings.append(
            Finding(
                path=path,
                line=location["row"],
                column=location["column"],
                severity="ERROR",
                code=item["code"],
                message=item["message"],
            )
        )
    return findings
