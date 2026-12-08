from app.application import create_runtime
from pytest_asyncio import fixture as async_fixture

from .bot import Bot
from .clock import Clock


@async_fixture(loop_scope="session")
async def bot(_http_client):
    clock = Clock()
    async with create_runtime(clock=clock.now) as runtime:
        yield Bot(_http_client, runtime, clock)
