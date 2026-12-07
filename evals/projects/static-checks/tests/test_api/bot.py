from dataclasses import dataclass

from httpx import AsyncClient as HTTP


@dataclass
class Bot:
    http: HTTP

    async def read(self):
        return await self.http.get("/resource")


class Gateway:
    def __init__(self):
        self.http = HTTP()


class Portal:
    def __init__(self, http: HTTP):
        self.http = http
