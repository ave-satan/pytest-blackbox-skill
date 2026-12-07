import pytest as pt


@pt.fixture(scope="function")
async def anyio_resource(anyio_backend):
    yield "ready"


@pt.mark.anyio
async def test_anyio(client):
    assert await client.read() == "ready"
