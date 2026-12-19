"""Shared data models for bundled analysis commands."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    configured: bool = False
    layout: str = "standard"
    prefer_test_classes: bool = True
    test_concurrency: bool = False
    compose_lifecycle: str = "disabled"
    external_services: str = "intercept"
    infrastructure: str = "existing-services"
    generators_backend: str = "faker"
    dependency_group: str | None = None
    coverage_rules: tuple[tuple[str, str], ...] = ()
    target: str = "in-process"
    configured_state_access: str | None = None

    @property
    def state_access(self) -> str:
        if self.configured_state_access is not None:
            return self.configured_state_access
        return "public" if self.target == "external" else "direct"


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    severity: str
    code: str
    message: str
    column: int = 1
    noqa_reason: str = ""


@dataclass(frozen=True)
class CheckResult:
    mode: str
    diagnostics: tuple[Finding, ...]
    semantic: tuple[Finding, ...]
    scopes: tuple[str, ...] = ()
    annotated: tuple[Finding, ...] = ()
