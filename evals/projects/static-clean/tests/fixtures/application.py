from dataclasses import dataclass

from pytest_asyncio import fixture as owns_fixture


@dataclass(frozen=True)
class _Prepared:
    identity: str


def _prepare():
    return _Prepared("support")


@owns_fixture(loop_scope="session")
async def _prepared():
    return _prepare()
