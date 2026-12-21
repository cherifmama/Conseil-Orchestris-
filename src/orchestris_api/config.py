"""Configuration lue depuis les variables d'environnement."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass


def _as_bool(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_path: str = "data/orchestris.db"
    allowed_origins: tuple[str, ...] = ()
    admin_token: str = ""
    notify_to: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    rate_limit_per_hour: int = 5
    retention_days: int = 730
    trust_proxy: bool = False

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        e = os.environ if env is None else env
        origins = tuple(o.strip() for o in e.get("ALLOWED_ORIGINS", "").split(",") if o.strip())
        return cls(
            database_path=e.get("DATABASE_PATH", cls.database_path),
            allowed_origins=origins,
            admin_token=e.get("ADMIN_TOKEN", ""),
            notify_to=e.get("NOTIFY_TO", ""),
            smtp_host=e.get("SMTP_HOST", ""),
            smtp_port=int(e.get("SMTP_PORT", "587")),
            smtp_user=e.get("SMTP_USER", ""),
            smtp_password=e.get("SMTP_PASSWORD", ""),
            smtp_from=e.get("SMTP_FROM", ""),
            rate_limit_per_hour=int(e.get("RATE_LIMIT_PER_HOUR", "5")),
            retention_days=int(e.get("RETENTION_DAYS", "730")),
            trust_proxy=_as_bool(e.get("TRUST_PROXY")),
        )
