"""Enhanced-toolchain capability detection."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec

ENHANCED_DEPENDENCIES = {
    "packaging": "packaging",
    "pathspec": "pathspec",
    "ruff": "ruff",
    "tomlkit": "tomlkit",
}

ENHANCED_REQUIREMENTS = (
    "ruff>=0.16,<0.17",
    "packaging>=24",
    "pathspec>=0.12",
    "tomlkit>=0.13",
)

BASELINE_DISTRIBUTIONS = frozenset(ENHANCED_DEPENDENCIES)


@dataclass(frozen=True)
class ToolchainStatus:
    available: tuple[str, ...]
    missing: tuple[str, ...]

    @property
    def complete(self) -> bool:
        return not self.missing


def _check_versions(available: set[str]) -> None:
    try:
        from packaging.requirements import Requirement
        from packaging.version import InvalidVersion, Version
    except ImportError:
        available.discard("packaging")
        return

    for constraint in ENHANCED_REQUIREMENTS:
        requirement = Requirement(constraint)
        if requirement.name not in available:
            continue
        try:
            installed = version(requirement.name)
            if not installed or Version(installed) not in requirement.specifier:
                available.remove(requirement.name)
        except (PackageNotFoundError, InvalidVersion, OSError, UnicodeError):
            available.remove(requirement.name)


def toolchain_status(*, check_versions: bool = True) -> ToolchainStatus:
    available = {
        distribution
        for distribution, module in ENHANCED_DEPENDENCIES.items()
        if find_spec(module) is not None
    }
    # Explicit fallback only inventories modules; it must not import optional tools.
    if check_versions and "packaging" in available:
        _check_versions(available)
    return ToolchainStatus(
        tuple(name for name in ENHANCED_DEPENDENCIES if name in available),
        tuple(name for name in ENHANCED_DEPENDENCIES if name not in available),
    )
