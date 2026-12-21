"""Notification par courriel (facultative). Aucune donnée personnelle dans les journaux."""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import Settings
from .db import ContactRecord

logger = logging.getLogger(__name__)


def send_notification(settings: Settings, record: ContactRecord) -> None:
    if not (settings.smtp_host and settings.notify_to):
        return
    msg = EmailMessage()
    msg["Subject"] = "Nouvelle demande d'échange - Orchestris"
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = settings.notify_to
    msg["Reply-To"] = record.email  # validé : aucun retour de ligne possible
    msg.set_content(
        f"Nom : {record.name}\nEntreprise : {record.company or '-'}\n"
        f"Courriel : {record.email}\nTéléphone : {record.phone or '-'}\n"
        f"Sujet : {record.topic}\n\n{record.message}\n"
    )
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        logger.warning("Échec d'envoi du courriel de notification (%s)", type(exc).__name__)
