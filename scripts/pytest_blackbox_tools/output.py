"""Ruff-like text and machine-readable output."""

from __future__ import annotations

import json
from dataclasses import asdict

from .models import CheckResult, Finding


def _line(finding: Finding) -> str:
    return (
        f"{finding.path}:{finding.line}:{finding.column}: "
        f"{finding.code} {finding.message} [{finding.severity.lower()}]"
    )


def _checklist(item: Finding) -> bool:
    return item.code.startswith("SEM")


def render_concise(result: CheckResult) -> str:
    lines = [f"pytest-blackbox checks: {result.mode}"]
    if result.scopes:
        lines.append("scope: " + ", ".join(result.scopes))
    lines.extend(_line(finding) for finding in result.diagnostics)
    local = [item for item in result.semantic if not _checklist(item)]
    checklist = [item for item in result.semantic if _checklist(item)]
    if local:
        lines.extend(["", "Local review tasks (not confirmed findings):"])
        lines.extend(map(_line, local))
    if checklist:
        lines.extend(["", "Semantic checklist (not confirmed findings):"])
        lines.extend(map(_line, checklist))
    errors = sum(item.severity == "ERROR" for item in result.diagnostics)
    warnings = sum(item.severity == "WARNING" for item in result.diagnostics)
    lines.extend(
        [
            "",
            (
                f"Found {errors} error(s), {warnings} warning(s), "
                f"{len(local)} local review task(s), {len(checklist)} checklist item(s)."
            ),
        ]
    )
    return "\n".join(lines)


def _record(finding: Finding) -> dict[str, object]:
    record = asdict(finding)
    if not finding.noqa_reason:
        del record["noqa_reason"]
    return record


def render_json(result: CheckResult) -> str:
    checklist = sum(_checklist(item) for item in result.semantic)
    return json.dumps(
        {
            "mode": result.mode,
            "scopes": list(result.scopes),
            "diagnostics": [_record(item) for item in result.diagnostics],
            "semantic": [_record(item) for item in result.semantic],
            "annotated": [_record(item) for item in result.annotated],
            "summary": {
                "errors": sum(item.severity == "ERROR" for item in result.diagnostics),
                "warnings": sum(
                    item.severity == "WARNING" for item in result.diagnostics
                ),
                "semantic": len(result.semantic),
                "local_review": len(result.semantic) - checklist,
                "checklist": checklist,
                "annotated": len(result.annotated),
            },
        },
        indent=2,
        sort_keys=True,
    )
