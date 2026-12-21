"""Application ASGI (Starlette)."""

from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from .config import Settings
from .db import Database
from .notifications import send_notification
from .ratelimit import RateLimiter
from .schemas import ContactRequest
from .security import client_ip, is_admin

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 16 * 1024
_SAFE_HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class PayloadTooLarge(Exception):
    pass


def respond(
    content: dict[str, Any],
    status: int = 200,
    headers: dict[str, str] | None = None,
    background: BackgroundTask | None = None,
) -> JSONResponse:
    return JSONResponse(
        content, status_code=status, headers={**_SAFE_HEADERS, **(headers or {})}, background=background
    )


async def read_limited(request: Request, limit: int = MAX_BODY_BYTES) -> bytes:
    size, chunks = 0, []
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise PayloadTooLarge
        chunks.append(chunk)
    return b"".join(chunks)


def _format_errors(exc: ValidationError) -> list[dict[str, str]]:
    # On ne renvoie jamais la valeur reçue : seulement le champ et le message.
    return [
        {
            "field": ".".join(str(p) for p in err["loc"]),
            "message": err["msg"].removeprefix("Value error, "),
        }
        for err in exc.errors()
    ]


def create_app(settings: Settings | None = None) -> Starlette:
    cfg = settings or Settings.from_env()
    db = Database(cfg.database_path)
    limiter = RateLimiter(cfg.rate_limit_per_hour)

    async def health(_: Request) -> Response:
        return respond({"status": "ok"})

    async def contact(request: Request) -> Response:
        allowed, retry_after = limiter.check(client_ip(request, cfg.trust_proxy))
        if not allowed:
            return respond(
                {"error": "too_many_requests", "message": "Trop de demandes. Réessayez plus tard."},
                429,
                {"Retry-After": str(retry_after)},
            )
        try:
            raw = await read_limited(request)
        except PayloadTooLarge:
            return respond({"error": "payload_too_large"}, 413)
        try:
            payload = json.loads(raw)
        except ValueError:
            return respond({"error": "invalid_json"}, 400)
        try:
            data = ContactRequest.model_validate(payload)
        except ValidationError as exc:
            return respond({"error": "validation_error", "details": _format_errors(exc)}, 422)

        if data.website:  # robot : on répond comme si tout allait bien, sans rien stocker
            return respond({"message": "Merci, votre demande a été reçue."}, 202)

        record = await run_in_threadpool(db.insert, data)
        task = BackgroundTask(send_notification, cfg, record) if cfg.notify_to else None
        return respond({"id": record.id, "message": "Merci, votre demande a été reçue."}, 201, background=task)

    def _admin_guard(request: Request) -> Response | None:
        if not cfg.admin_token:
            return respond({"error": "not_found"}, 404)
        if not is_admin(request, cfg.admin_token):
            return respond({"error": "unauthorized"}, 401, {"WWW-Authenticate": "Bearer"})
        return None

    async def list_requests(request: Request) -> Response:
        if (denied := _admin_guard(request)) is not None:
            return denied
        try:
            limit = int(request.query_params.get("limit", "50"))
            offset = int(request.query_params.get("offset", "0"))
        except ValueError:
            return respond({"error": "invalid_pagination"}, 400)
        if not (1 <= limit <= 200 and offset >= 0):
            return respond({"error": "invalid_pagination"}, 400)
        rows = await run_in_threadpool(db.list, limit, offset)
        return respond({"items": [r.as_dict() for r in rows]})

    async def delete_request(request: Request) -> Response:
        if (denied := _admin_guard(request)) is not None:
            return denied
        deleted = await run_in_threadpool(db.delete, request.path_params["request_id"])
        return respond({"deleted": True}) if deleted else respond({"error": "not_found"}, 404)

    app = Starlette(
        routes=[
            Route("/health", health, methods=["GET"]),
            Route("/api/contact", contact, methods=["POST"]),
            Route("/api/admin/requests", list_requests, methods=["GET"]),
            Route("/api/admin/requests/{request_id:int}", delete_request, methods=["DELETE"]),
        ],
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=list(cfg.allowed_origins),
                allow_methods=["POST"],
                allow_headers=["Content-Type"],
                max_age=600,
            )
        ],
    )
    app.state.db = db
    app.state.settings = cfg
    return app
