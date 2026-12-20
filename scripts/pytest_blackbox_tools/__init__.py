"""Bundled pytest-blackbox analysis tools."""

import sys

if sys.version_info < (3, 11):  # noqa: UP036 - direct script runs can use an older interpreter
    raise SystemExit("pytest-blackbox scripts require Python 3.11 or newer")
