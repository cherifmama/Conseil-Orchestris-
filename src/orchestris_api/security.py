"""Aides de sécurité : adresse du client et authentification administrateur."""

from __future__ import annotations

import hmac

from starlette.requests import Request


def client_ip(request: Request, trust_proxy: bool) -> str:
    if trust_proxy:
        forwarded = request.headers.get("x-forwarded-for", "")
        first = forwarded.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


def is_admin(request: Request, token: str) -> bool:
    """Compare en temps constant. Un jeton vide désactive l'accès."""
    if not token:
        return False
    header = request.headers.get("authorization", "")
    scheme, _, supplied = header.partition(" ")
    if scheme.lower() != "bearer":
        return False
    return hmac.compare_digest(supplied.encode(), token.encode())
