"""Validation des données entrantes."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Topic = Literal[
    "diagnostic-express",
    "imap-360",
    "sprint-implantation",
    "programme-transformation",
    "optimisation-continue",
    "autre",
]

_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$"


class ContactRequest(BaseModel):
    """Demande d'échange envoyée depuis le site."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: Annotated[str, StringConstraints(min_length=2, max_length=100)]
    email: Annotated[str, StringConstraints(max_length=254, pattern=_EMAIL)]
    message: Annotated[str, StringConstraints(min_length=10, max_length=3000)]
    topic: Topic = "autre"
    company: Annotated[str, StringConstraints(max_length=120)] = ""
    phone: Annotated[str, StringConstraints(max_length=30, pattern=r"^[0-9+()\-.\s]*$")] = ""
    consent: bool
    # Champ piège : invisible pour une personne, rempli par les robots.
    website: str = Field(default="", max_length=200)

    @field_validator("name", "company", "message")
    @classmethod
    def no_control_chars(cls, value: str) -> str:
        if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
            raise ValueError("Caractères non autorisés.")
        return value

    @field_validator("consent")
    @classmethod
    def consent_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Le consentement est requis pour traiter votre demande.")
        return value
