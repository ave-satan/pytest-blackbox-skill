from dataclasses import dataclass
from typing import Protocol

import httpx as http


class Readable(Protocol):
    async def read(self) -> str: ...


@dataclass
class Bot:
    _http: http.AsyncClient

    async def read(self):
        return await self._http.get("/resource")


@dataclass
class Storage:
    http: Readable


@dataclass
class _Transport:
    http: http.AsyncClient


class Gateway:
    def __init__(self):
        self._http = http.AsyncClient()


class LocalTransport:
    def __init__(self, http):
        self.http = http.AsyncClient()
