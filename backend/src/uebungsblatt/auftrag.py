"""Die Datei uebung.toml in einem Ordner: Angaben zum Material und, wenn gewünscht, die Blätter, die entstehen sollen."""

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .modelle import NIVEAUS, Fehler, Herkunft, Niveau
from .texte import txt

NAME = "uebung.toml"

VORLAGE = """# Angaben für alle Arbeitsblätter in diesem Ordner und seinen Unterordnern.
# Ein Unterordner kann eine eigene uebung.toml haben; sie gilt dort zuerst.

fach = "M"             # Kürzel oder Name, siehe „uebung plan faecher“
klasse = "6"
herkunft = "verlag"    # eigen, offen oder verlag (verlag wird nie an die KI gesendet)

# Was „uebung los“ erzeugen soll. Für weitere Blätter den Abschnitt wiederholen.
# Bitte keine Angaben über Schülerinnen und Schüler eintragen.

[[blatt]]
wunsch = "Bruchrechnung, Thema Fußball"
niveau = "GME"
anzahl = 4
# standards = ["3.1.1 (16)"]    # sonst sucht das Programm selbst
# layout = "schule"
"""


class BlattAuftrag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    wunsch: str = Field(min_length=1)
    fach: str | None = None
    klasse: str | None = None
    niveau: str = "GME"
    anzahl: int = Field(4, ge=1, le=10)
    vorlagen: int = Field(3, ge=0, le=10)
    standards: list[str] | None = None
    layout: str | None = None

    @field_validator("klasse", mode="before")
    @classmethod
    def klasse_als_text(cls, v: object) -> object:
        return str(v) if type(v) is int else v

    @field_validator("niveau")
    @classmethod
    def niveaus_gueltig(cls, v: str) -> str:
        lies_niveaus(v)
        return v


class Auftrag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fach: str | None = None
    klasse: str | None = None
    herkunft: Herkunft | None = None
    blatt: list[BlattAuftrag] = []

    _klasse = field_validator("klasse", mode="before")(BlattAuftrag.klasse_als_text.__func__)


def lies_niveaus(text: str) -> list[Niveau]:
    if not text or set(text.upper()) - set(NIVEAUS):
        raise ValueError(txt("Als Niveau gehen G, M und E, zum Beispiel GM."))
    return [n for n in NIVEAUS if n in text.upper()]


def lies(datei: Path) -> Auftrag:
    try:
        return Auftrag.model_validate(tomllib.loads(datei.read_text("utf-8-sig")))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise Fehler(txt("{datei} ist nicht lesbar: {e}", datei=datei, e=e)) from e
    except ValidationError as e:
        f = e.errors()[0]
        ort = " > ".join(str(x + 1) if isinstance(x, int) else x for x in f["loc"])
        text = txt("Diese Angabe gibt es nicht.") if f["type"] == "extra_forbidden" else txt("Diese Angabe fehlt.") if f["type"] == "missing" else f["msg"].removeprefix("Value error, ")
        raise Fehler(txt("{datei} ist fehlerhaft bei „{ort}“: {text}", datei=datei, ort=ort, text=text)) from e


class Angaben:
    """Sucht für jede Datei die geltenden Angaben: vom eigenen Ordner aufwärts, die nächste Angabe zählt."""

    def __init__(self) -> None:
        self._gelesen: dict[Path, Auftrag | None] = {}

    def fuer(self, datei: Path, wurzel: Path) -> Auftrag:
        aus = Auftrag()
        ordner = datei.parent
        while True:
            if ordner not in self._gelesen:
                self._gelesen[ordner] = lies(ordner / NAME) if (ordner / NAME).is_file() else None
            if a := self._gelesen[ordner]:
                aus = Auftrag(fach=aus.fach or a.fach, klasse=aus.klasse or a.klasse, herkunft=aus.herkunft or a.herkunft)
            if ordner == wurzel or ordner == ordner.parent:
                return aus
            ordner = ordner.parent
