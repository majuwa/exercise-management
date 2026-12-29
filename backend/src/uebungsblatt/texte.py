"""Texte für Menschen: Übersetzung und Schreibweisen, die Fenster und Kommandozeile gemeinsam nutzen.

Der deutsche Text im Code ist zugleich der Schlüssel für die Übersetzung in sprachen/en.json.
Arbeitsblätter, Anfragen an die KI und Befehle bleiben immer deutsch.
"""

from __future__ import annotations

import json
from functools import cache
from importlib.resources import files
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .erzeugen import Vorhaben
    from .sammlung import Bericht

SPRACHEN = {"de": "Deutsch", "en": "English"}
_sprache = "de"


def setze_sprache(sprache: str) -> None:
    global _sprache
    _sprache = sprache


@cache
def _tabelle(sprache: str) -> dict[str, str]:
    return {} if sprache == "de" else json.loads((files("uebungsblatt") / "sprachen" / f"{sprache}.json").read_text("utf-8"))


def txt(text: str, /, **werte: object) -> str:
    """Der Text in der gewählten Sprache. Fehlt eine Übersetzung, bleibt er deutsch."""
    text = _tabelle(_sprache).get(text, text)
    return text.format(**werte) if werte else text


def geld(x: float) -> str:
    betrag = txt("{cent:.2g} US-Cent", cent=x * 100) if x < 1 else f"{x:.2f} $"
    return betrag.replace(".", ",") if _sprache == "de" else betrag


def pruefpreis(v: Vorhaben) -> str:
    """Was eine anschließende KI-Prüfung kostet, oder warum sie nicht geht."""
    if v.pruefmodell is None:
        return txt("Prüfung nicht möglich: Das gewählte Modell dafür gibt es nicht mehr. Bitte unter Einstellungen ein anderes wählen.")
    return txt("Prüfung: etwa {kosten}, höchstens {hoechstens} ({id})", kosten=geld(v.pruefkosten[0]), hoechstens=geld(v.pruefkosten[1]), id=v.pruefmodell.id)


def lesebericht(b: Bericht) -> list[str]:
    return [txt("{neu} Dateien gelesen, {aufgaben} Aufgaben gefunden, {unveraendert} Dateien unverändert.", neu=b.neu, aufgaben=b.aufgaben, unveraendert=b.unveraendert)]
