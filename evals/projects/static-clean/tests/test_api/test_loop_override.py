from pytest import mark as marks

pytestmark = marks.asyncio(loop_scope="function")


@marks.asyncio(loop_scope="session")
async def test_override(client):
    assert await client.read() == "ready"


@marks.asyncio(loop_scope="module")
class TestOverride:
    @marks.asyncio(loop_scope="session")
    async def test_override(self, client):
        assert await client.read() == "ready"


@marks.asyncio(loop_scope="session")
@marks.asyncio(loop_scope="function")
async def test_multiple_marks(client):
    assert await client.read() == "ready"
