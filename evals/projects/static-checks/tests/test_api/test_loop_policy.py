import pytest as pt
from pytest import mark as marks
from pytest_asyncio import fixture as async_fixture


@marks.asyncio(loop_scope="class")
async def test_class_loop(client):
    assert await client.read() == "ready"


@pt.mark.asyncio(scope="module")
class TestModuleLoop:
    async def test_inherited_loop(self, client):
        assert await client.read() == "ready"


@async_fixture(scope="function", loop_scope="function")
async def loop_resource():
    yield "ready"


@pt.fixture(scope="function", loop_scope="module")
async def auto_resource():
    yield "ready"
