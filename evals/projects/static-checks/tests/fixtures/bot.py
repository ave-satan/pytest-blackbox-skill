from dataclasses import dataclass as record

from httpx import AsyncClient

from .clock import Clock


@record(frozen=True)
class Bot:
    _http: AsyncClient
    _jobs: object
    clock: Clock

    async def click(self):
        return await self._http.post("/actions")

    async def deliver_once(self):
        return await self._jobs.deliver_once()
