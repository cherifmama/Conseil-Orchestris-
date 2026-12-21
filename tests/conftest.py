"""Client ASGI minimal : permet de tester sans httpx."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field

import pytest

from orchestris_api.app import create_app
from orchestris_api.config import Settings


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    json_data: dict = field(default_factory=dict)


class ASGIClient:
    def __init__(self, app, ip: str = "203.0.113.5") -> None:
        self.app = app
        self.ip = ip

    def request(self, method, path, *, json_body=None, raw=None, headers=None, query=""):
        body = raw if raw is not None else (json.dumps(json_body).encode() if json_body is not None else b"")
        hdrs = {"content-type": "application/json", **(headers or {})}
        if body:
            hdrs.setdefault("content-length", str(len(body)))
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "path": path,
            "raw_path": path.encode(),
            "query_string": query.encode(),
            "headers": [(k.lower().encode(), v.encode()) for k, v in hdrs.items()],
            "client": (self.ip, 50000),
            "server": ("test", 80),
            "scheme": "http",
        }
        return asyncio.run(self._call(scope, body))

    async def _call(self, scope, body):
        sent = {"done": False}

        async def receive():
            if not sent["done"]:
                sent["done"] = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        status, headers, chunks = 0, {}, []

        async def send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers.update({k.decode(): v.decode() for k, v in message["headers"]})
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        await self.app(scope, receive, send)
        data = b"".join(chunks)
        try:
            parsed = json.loads(data) if data else {}
        except ValueError:
            parsed = {}
        return Response(status, headers, data, parsed)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)


VALID = {
    "name": "Marie Tremblay",
    "email": "marie@exemple.ca",
    "message": "Nous aimerions comprendre où automatiser notre facturation.",
    "topic": "imap-360",
    "company": "Tremblay inc.",
    "phone": "514-555-0123",
    "consent": True,
}


@pytest.fixture
def valid_payload():
    return dict(VALID)


@pytest.fixture
def settings(tmp_path):
    return Settings(
        database_path=str(tmp_path / "t.db"),
        allowed_origins=("https://site.exemple",),
        admin_token="secret-token-123",
        rate_limit_per_hour=5,
    )


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    return ASGIClient(app)
