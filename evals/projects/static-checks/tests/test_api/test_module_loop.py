from pytest import mark as marks

pytestmark = [marks.asyncio(loop_scope="package")]


async def test_inherited_module_loop(client):
    assert await client.read() == "ready"
