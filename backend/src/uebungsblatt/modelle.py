"""Datenformate."""

import math
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Niveau = Literal["G", "M", "E"]
NIVEAUS: tuple[Niveau, ...] = ("G", "M", "E")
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
    # Nur bei Klassenarbeiten: Punkte und wofür es sie gibt
    p: int = Field(0, ge=0, le=100)
    b: str = ""

    @field_validator("f", "l")
    @classmethod
    def nicht_leer(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("leer")
        return v.strip()


FigurArt = Literal["zahlenstrahl", "koordinaten", "geraden", "rechteck", "dreieck", "kreis", "bruch", "balken"]


class Figur(BaseModel):
    """Eine Zeichnung als Daten. Was die Werte bedeuten, steht in den Regeln für die KI (ki.REGELN_ZEICHNUNG)."""

    art: FigurArt
    werte: list[float] = Field(max_length=40)
    namen: list[str] = Field(default=[], max_length=20)

    @model_validator(mode="after")
    def zeichenbar(self) -> "Figur":
        w = self.werte
        if not all(math.isfinite(x) and abs(x) <= 100_000 for x in w) or any(len(n) > 30 for n in self.namen):
            raise ValueError("unbrauchbar")
        ok = {
            "zahlenstrahl": lambda: len(w) >= 3 and w[1] > w[0] and w[2] > 0 and (w[1] - w[0]) / w[2] <= 40 and all(w[0] <= x <= w[1] for x in w[3:]),
            "koordinaten": lambda: 2 <= len(w) <= 30 and len(w) % 2 == 0 and all(abs(x) <= 50 for x in w),
            # Jede Gerade muss durch das Feld von -6 bis 6 laufen, sonst wäre nichts zu sehen.
            "geraden": lambda: len(w) in (2, 4, 6) and all(abs(x) <= 20 for x in w) and all(abs(b) < 6 + 6 * abs(m) for m, b in zip(w[::2], w[1::2], strict=True)),
            "rechteck": lambda: len(w) == 2 and min(w) > 0,
            "dreieck": lambda: len(w) == 3 and min(w) > 0 and 2 * max(w) < sum(w),
            "kreis": lambda: len(w) == 1 and w[0] > 0,
            "bruch": lambda: len(w) == 2 and all(x == int(x) for x in w) and 1 <= w[1] <= 24 and 0 <= w[0] <= w[1],
            "balken": lambda: 1 <= len(w) <= 12 and len(self.namen) == len(w) and min(w) >= 0 and max(w) > 0,
        }[self.art]()
        if not ok:
            raise ValueError("Werte passen nicht zur Zeichnung")
        return self


class NiveauTeil(BaseModel):
    zusatz: str = ""
    items: list[Item] = Field(min_length=1, max_length=26)
    figur: Figur | None = None


class Aufgabe(BaseModel):
    titel: str = Field(min_length=1)
    auftrag: str
    zeilen: int = Field(ge=0, le=20)
    niveaus: dict[Niveau, NiveauTeil]
    # Dateiname eines Bildes im Ordner „bilder“ und, wenn die KI es kennen soll, seine Beschreibung
    bild: str = Field("", pattern=r"^([0-9a-f]{16}\.(png|jpg))?$")
    bildtext: str = ""


Feld = Literal["titel", "auftrag", "zusatz", "punkt", "notiz", "frage", "loesung", "sonst"]


class Befund(BaseModel):
    """Ein Einwand der KI-Prüfung. nr und teil zählen ab 1, 0 heißt: das Ganze."""

    nr: int = 0
    niveau: Niveau | None = None
    teil: int = 0
    feld: Feld = "sonst"
    problem: str
    # Der beanstandete Text. Steht er nicht mehr an dieser Stelle, ist der Befund überholt.
    alt: str = ""
    # Vorschlag für das ganze Feld; leer, wenn es keinen gibt
    neu: str = ""


class Pruefung(BaseModel):
    befunde: list[Befund]
    # Prüfsumme des geprüften Inhalts
    stand: str


class Bezug(BaseModel):
    bezug: str
    texte: dict[Niveau, str]


class Arbeit(BaseModel):
    """Was eine Klassenarbeit über ein Arbeitsblatt hinaus hat. Die Punkte stehen bei den Teilaufgaben."""

    minuten: int = Field(45, ge=10, le=240)
    hilfsmittel: str = ""
    # Ab so viel Prozent der Punkte gibt es die Noten 1 bis 5. Leer heißt: ohne Noten.
    schluessel: list[int] = []


class Wort(BaseModel):
    """Ein schwieriges Wort mit Erklärung."""

    wort: str = Field(min_length=1, max_length=60)
    erklaerung: str = Field(min_length=1, max_length=300)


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
    # None bei einem gewöhnlichen Arbeitsblatt
    arbeit: Arbeit | None = None
    pruefung: Pruefung | None = None
    # Bilder aus den Vorlagen, zur Auswahl beim Bearbeiten
    bilder: list[str] = []
    # Bei zwei Gruppen „A“, „B“, …; vergeben merkt sich beim Original die schon erzeugten
    gruppe: str = ""
    vergeben: list[str] = []
    # Zusatz zum Ordnernamen, z. B. „Übung“ oder „Nachschreibarbeit“
    fassung: str = ""
    checkliste: list[str] = []
    woerter: list[Wort] = []


FolienArt = Literal["frage", "erklaerung", "beispiel", "aufgaben", "merke"]


class Folie(BaseModel):
    """Eine Folie mit Punkten oder, bei der Art „aufgaben“, mit Aufgaben je Niveau; dann sind die Punkte die Arbeitsanweisung."""

    art: FolienArt
    titel: str = Field(min_length=1)
    punkte: list[str] = []
    aufgaben: dict[Niveau, list[Item]] = {}
    notiz: str = ""

    @field_validator("punkte")
    @classmethod
    def ohne_leere(cls, v: list[str]) -> list[str]:
        return [p.strip() for p in v if p.strip()]

    @model_validator(mode="after")
    def hat_inhalt(self) -> "Folie":
        if self.art == "aufgaben" and not (self.aufgaben and all(self.aufgaben.values())):
            raise ValueError("ohne Aufgaben")
        if self.art != "aufgaben" and not self.punkte:
            raise ValueError("ohne Text")
        return self


class Foliensatz(BaseModel):
    titel: str
    fach: str
    klasse: str
    niveaus: list[Niveau]
    wunsch: str
    standards: list[Bezug]
    vorlagen: list[str] = []
    folien: list[Folie]
    erstellt: str
    # Zuletzt geschriebene PowerPoint-Datei. Weicht die Prüfsumme ab, hat die Lehrkraft die Datei selbst geändert.
    pptx: str = "Folien.pptx"
    pptx_summe: str = ""
    pruefung: Pruefung | None = None
