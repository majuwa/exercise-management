"""Einstellungen, Schlüssel und Kosten."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import typer
from pydantic import BaseModel, ValidationError

from .modelle import Anbieter, Fehler
from .texte import txt


class Einstellungen(BaseModel):
    ordner: str = "~/Unterricht"
    anbieter: Anbieter = "eden"
    modell_eden: str = "mistral-5-flash"
    modell_openrouter: str = "mistralai/mistral-5-flash"
    # Modell für die KI-Prüfung. Leer heißt: dasselbe wie zum Erzeugen.
    pruefmodell_eden: str = ""
    pruefmodell_openrouter: str = ""
    limit: float = 5.0
    layout: str = "standard"
    # Voreinstellung für neue Klassenarbeiten: ab so viel Prozent gibt es die Noten 1 bis 5. Leer heißt: ohne Noten.
    notenschluessel: list[int] = [90, 70, 50, 30, 10]
    sprache: Literal["de", "en"] = "de"
    suche: Literal["wort", "lokal"] = "wort"
    pruefen: bool = False
    # Worauf die KI-Prüfung achten soll. Leer heißt: die mitgelieferte Beschreibung.
    pruefung_blatt: str = ""
    pruefung_arbeit: str = ""
    pruefung_loesungen: str = ""
    pruefung_folien: str = ""

    @property
    def pfad(self) -> Path:
        return Path(self.ordner).expanduser()

    @property
    def modell(self) -> str:
        return self.modell_eden if self.anbieter == "eden" else self.modell_openrouter

    @property
    def pruefmodell(self) -> str:
        return (self.pruefmodell_eden if self.anbieter == "eden" else self.pruefmodell_openrouter) or self.modell


def datenordner() -> Path:
    return Path(os.environ.get("UEBUNGSBLATT_DATEN") or typer.get_app_dir("uebungsblatt-cli"))


def schreibe_json(pfad: Path, daten: object) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(f"{pfad.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(pfad)


def lade() -> Einstellungen:
    pfad = datenordner() / "einstellungen.json"
    if not pfad.exists():
        return Einstellungen()
    try:
        return Einstellungen.model_validate_json(pfad.read_text("utf-8"))
    except ValidationError as e:
        raise Fehler(txt("Die Einstellungen in {pfad} sind fehlerhaft: {grund}", pfad=pfad, grund=e.errors()[0]['msg'])) from e


def speichere(e: Einstellungen) -> None:
    schreibe_json(datenordner() / "einstellungen.json", e.model_dump())


def schluessel(anbieter: Anbieter) -> str:
    if wert := os.environ.get(f"UEBUNGSBLATT_{anbieter.upper()}_KEY"):
        return wert
    import keyring
    from keyring.errors import KeyringError

    try:
        wert = keyring.get_password("uebungsblatt", anbieter)
    except KeyringError:
        wert = None
    if not wert:
        raise Fehler(txt("Es ist kein Schlüssel hinterlegt. Bitte unter Einstellungen eintragen oder im Terminal: uebung schluessel {anbieter}", anbieter=anbieter))
    return wert


def speichere_schluessel(anbieter: Anbieter, wert: str) -> None:
    import keyring
    from keyring.errors import KeyringError

    try:
        keyring.set_password("uebungsblatt", anbieter, wert.strip())
    except KeyringError as e:
        raise Fehler(txt("Auf diesem Computer gibt es keinen Schlüsselbund. Setze stattdessen die Umgebungsvariable UEBUNGSBLATT_{anbieter}_KEY.", anbieter=anbieter.upper())) from e


# --- Kosten ---

def buche(anbieter: str, modell: str, ein: int, aus: int, kosten: float, geschaetzt: bool) -> None:
    pfad = datenordner() / "kosten.jsonl"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    zeile = {"zeit": datetime.now().astimezone().isoformat(), "anbieter": anbieter, "modell": modell, "ein": ein, "aus": aus, "kosten": kosten, "geschaetzt": geschaetzt}
    with pfad.open("a", encoding="utf-8") as f:
        f.write(json.dumps(zeile) + "\n")


def kosten_monat() -> tuple[float, int]:
    """US-Dollar und Zahl der Anfragen im laufenden Monat."""
    pfad = datenordner() / "kosten.jsonl"
    if not pfad.exists():
        return 0.0, 0
    monat = datetime.now().astimezone().strftime("%Y-%m")
    zeilen = [z for z in map(json.loads, pfad.read_text("utf-8").splitlines()) if z["zeit"].startswith(monat)]
    return sum(z["kosten"] for z in zeilen), len(zeilen)
