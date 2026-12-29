"""Datenformate. Bildungspläne haben dasselbe Format wie in der Electron-App."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Niveau = Literal["G", "M", "E"]
NIVEAUS: tuple[Niveau, ...] = ("G", "M", "E")
Herkunft = Literal["eigen", "offen", "verlag"]
Anbieter = Literal["eden", "openrouter"]


class Fehler(Exception):
    """Ein Problem, das der Lehrkraft in einem Satz erklärt werden kann."""


class Standard(BaseModel):
    id: str
    nr: str
    gruppe: str | None = None
    texte: dict[Niveau, str] = {}
    hinweise: dict[Niveau, str] | None = None
    unsicher: bool | None = None


class Bereich(BaseModel):
    nr: str
    titel: str
    stufe: str
    url: str | None = None
    standards: list[Standard]


class Meldung(BaseModel):
    ort: str
    text: str
    url: str | None = None


class Bildungsplan(BaseModel):
    id: str
    code: str
    fach: str
    version: str
    quelle: str
    importiert: str
    bereiche: list[Bereich]
    meldungen: list[Meldung] = []


class Item(BaseModel):
    f: str
    l: str

    @field_validator("f", "l")
    @classmethod
    def nicht_leer(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("leer")
        return v.strip()


class NiveauTeil(BaseModel):
    zusatz: str = ""
    items: list[Item] = Field(min_length=1, max_length=26)


class Aufgabe(BaseModel):
    titel: str = Field(min_length=1)
    auftrag: str
    zeilen: int = Field(ge=0, le=20)
    niveaus: dict[Niveau, NiveauTeil]


class Bezug(BaseModel):
    bezug: str
    texte: dict[Niveau, str]


class Blatt(BaseModel):
    titel: str
    fach: str
    klasse: str
    niveaus: list[Niveau]
    wunsch: str
    standards: list[Bezug]
    vorlagen: list[str] = []
    aufgaben: list[Aufgabe]
    erstellt: str
