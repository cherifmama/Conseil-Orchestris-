"""Ligne de commande : `python -m orchestris_api serve|purge`."""

from __future__ import annotations

import argparse
import logging
import os

from .app import create_app
from .config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(prog="orchestris_api")
    parser.add_argument("command", choices=["serve", "purge"])
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = Settings.from_env()
    app = create_app(settings)
    if args.command == "purge":
        count = app.state.db.purge_older_than(settings.retention_days)
        print(f"{count} demande(s) supprimée(s) (plus de {settings.retention_days} jours).")
        return
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",  # noqa: S104 - exposé par le conteneur
        port=int(os.environ.get("PORT", "8000")),
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
