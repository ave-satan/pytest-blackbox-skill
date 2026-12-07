import pytest as pt
from pytest import mark as marks
from pytest_asyncio import fixture as async_fixture


@marks.asyncio(loop_scope="session")
async def test_session_loop(client):
    assert await client.read() == "ready"


@async_fixture(scope="function", loop_scope="session")
async def resource():
    yield "ready"


@pt.fixture(scope="function")
def synchronous_resource():
    return "ready"


@marks.asyncio(loop_scope="function")
def test_synchronous_marker():
    assert True


@marks.anyio
async def test_anyio(client):
    assert await client.read() == "ready"


def unrelated_fixture(*, loop_scope):
    return lambda function: function


@unrelated_fixture(loop_scope="function")
async def helper():
    return "ready"
