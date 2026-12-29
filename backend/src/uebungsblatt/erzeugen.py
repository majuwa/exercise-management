"""Vom Wunsch zum Arbeitsblatt oder zu Folien: passende Vorlagen und Standards finden, einmal fragen, prüfen, ablegen."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from pathlib import Path
from typing import TypeVar

from pydantic import ValidationError

from . import einstellungen as ein
from .bedeutung import Bedeutung
from .bildungsplan import finde_standards, lade, nenne_standards, waehle_plan
from .ki import BLATT, FOLIEN, Art, Inhalt, Modell, Zugang, schaetze, schreibe_anfrage
from .modelle import Bezug, Bildungsplan, Blatt, Fehler, Foliensatz, Niveau
from .sammlung import Sammlung, Treffer
from .texte import geld, txt

MAX_ZEICHEN = 4000
BLATTDATEI, FOLIENDATEI = "blatt.json", "folien.json"

T = TypeVar("T", Blatt, Foliensatz)


@dataclass
class Vorhaben:
    """Alles, was vor dem Senden feststeht und gezeigt werden kann."""

    art: Art
    inhalt: Inhalt
    vorlagen: list[Treffer]
    anfrage: str
    modell: Modell
    tokens: int
    grenze: int
    kosten: float
    kosten_max: float


@dataclass
class Ergebnis:
    werk: Blatt | Foliensatz
    kosten: float
    geschaetzt: bool
    aus_speicher: bool
    fehlend: int


_je_ordner = cache(Bedeutung)


def gemerkte_bedeutung() -> Bedeutung:
    """Immer dasselbe Objekt, damit das Sprachmodell nur einmal im Arbeitsspeicher liegt."""
    return _je_ordner(ein.datenordner())


def bedeutung(e: ein.Einstellungen) -> Bedeutung | None:
    """Die Suche nach Bedeutung, wenn sie eingeschaltet und das Sprachmodell geladen ist. Sonst bleibt die Wortsuche."""
    b = gemerkte_bedeutung()
    return b if e.suche == "lokal" and b.vorhanden() else None


def sammlung(e: ein.Einstellungen) -> Sammlung:
    return Sammlung(ein.datenordner() / "sammlung.sqlite", bedeutung(e))


def waehle_vorlagen(treffer: list[Treffer], hoechstens: int) -> list[Treffer]:
    """Die besten Aufgaben, ohne Doppelte und mit begrenzter Länge."""
    if not treffer:
        return []
    gut = [t for t in treffer if t.titel != "Vorspann" and t.wert >= treffer[0].wert * 0.3]
    gewaehlt, texte, zeichen = [], set(), 0
    for t in gut:
        norm = re.sub(r"\W", "", t.text).lower()
        if norm in texte or len(gewaehlt) >= hoechstens or zeichen + len(t.text) > MAX_ZEICHEN:
            continue
        texte.add(norm)
        zeichen += len(t.text)
        gewaehlt.append(t)
    return gewaehlt


def _passende(s: Sammlung, wunsch: str, klasse: str, fach: str, plan: Bildungsplan | None) -> list[Treffer]:
    # Dateien können mit dem Kürzel oder dem Namen des Fachs eingelesen worden sein, das Fenster nennt die Kennung des Plans.
    namen = {n.lower() for n in (fach, "", *((plan.id, plan.code, plan.fach) if plan else ()))}
    return [t for t in s.suche(wunsch, klasse=klasse) if t.fach.lower() in namen]


def vorschlaege(e: ein.Einstellungen, wunsch: str, *, fach: str, klasse: str, niveaus: list[Niveau]) -> tuple[list[Bezug], list[Treffer]]:
    """Bis zu acht Standards und zwölf Aufgaben zum Auswählen, beste zuerst."""
    plan = waehle_plan(lade(e.pfad), fach)
    aufgaben = [t for t in _passende(sammlung(e), wunsch, klasse, fach, plan) if t.titel != "Vorspann"]
    return finde_standards(plan, wunsch, klasse, niveaus, 8, bedeutung(e)), aufgaben[:12]


def plane(e: ein.Einstellungen, zugang: Zugang, wunsch: str, *, fach: str, klasse: str, niveaus: list[Niveau], anzahl: int,
          vorlagen: int = 3, aufgaben: list[int] | None = None, standards: list[str] | None = None, art: Art = BLATT) -> Vorhaben:
    plaene = lade(e.pfad)
    bezuege: list[Bezug] = []
    plan, fachname = None, fach
    if plaene or standards:
        plan = waehle_plan(plaene, fach)
        fachname = plan.fach
        bezuege = nenne_standards(plan, standards, niveaus) if standards is not None else finde_standards(plan, wunsch, klasse, niveaus, bedeutung=bedeutung(e))

    s = sammlung(e)
    if aufgaben is not None:
        alle = {t.id: t for t in s.alle()}
        if fehlt := [i for i in aufgaben if i not in alle]:
            raise Fehler(txt("Aufgabe {nummer} gibt es in der Sammlung nicht.", nummer=fehlt[0]))
        gewaehlt = [alle[i] for i in aufgaben]
    else:
        gewaehlt = waehle_vorlagen(_passende(s, wunsch, klasse, fach, plan), vorlagen)

    inhalt = Inhalt(fachname, klasse, niveaus, anzahl, wunsch, bezuege, [t.text for t in gewaehlt])
    modell = next((m for m in zugang.modelle() if m.id == e.modell), None)
    if modell is None:
        raise Fehler(txt("Das Modell „{modell}“ ist bei {name} nicht verfügbar. Mit „uebung modelle“ siehst du die Auswahl.", modell=e.modell, name=zugang.name))
    anfrage = schreibe_anfrage(inhalt, art)
    return Vorhaben(art, inhalt, gewaehlt, anfrage, modell, *schaetze(anfrage, art, anzahl, niveaus, modell))


def erzeuge(v: Vorhaben, zugang: Zugang, limit: float, neu: bool = False) -> Ergebnis:
    i, art = v.inhalt, v.art
    kennung = hashlib.sha256(json.dumps([zugang.anbieter, v.modell.id, v.anfrage]).encode()).hexdigest()
    speicher = ein.datenordner() / "speicher" / f"{kennung}.json"
    if speicher.exists() and not neu:
        typ = Foliensatz if art is FOLIEN else Blatt
        return Ergebnis(typ.model_validate_json(speicher.read_text("utf-8")), 0, False, True, 0)

    kosten, geschaetzt = 0.0, False

    def sende(anfrage: str, anzahl: int):
        nonlocal kosten, geschaetzt
        _, grenze, erwartet, hoechstens = schaetze(anfrage, art, anzahl, i.niveaus, v.modell)
        rest = limit - ein.kosten_monat()[0]
        if hoechstens > rest:
            raise Fehler(txt("Diese Anfrage könnte bis zu {hoechstens} kosten. In diesem Monat sind noch {rest} frei. Es wurde nichts gesendet.", hoechstens=geld(hoechstens), rest=geld(max(rest, 0))))
        a = zugang.frage(v.modell, anfrage, art, i.niveaus, grenze)
        # Ohne Angaben zum Verbrauch zählt die Schätzung, damit die Monatsgrenze trotzdem greift.
        if not a.ein and not a.kosten:
            a.kosten, a.geschaetzt = erwartet, True
        ein.buche(zugang.anbieter, v.modell.id, a.ein, a.aus, a.kosten, a.geschaetzt)
        kosten += a.kosten
        geschaetzt |= a.geschaetzt
        return art.lies(a.text, i.niveaus, anzahl)

    def fehlen() -> int:
        # Ein Foliensatz ohne Aufgabenfolie ist auch bei voller Zahl nicht fertig.
        ohne_aufgaben = art is FOLIEN and not any(f.art == "aufgaben" for f in teile)
        return max(i.anzahl - len(teile), int(ohne_aufgaben))

    titel, teile = sende(v.anfrage, i.anzahl)
    if fehlend := fehlen():
        # Höchstens eine Wiederholung, und nur für die fehlenden Teile.
        schon = "; ".join(t.titel for t in teile)
        wunsch = i.wunsch + (f"\nSchon vorhanden, nicht wiederholen: {schon}" if schon else "")
        if art is FOLIEN and teile and not any(f.art == "aufgaben" for f in teile):
            wunsch += '\nEs fehlt noch eine Folie der Art "aufgaben".'
        try:
            titel2, weitere = sende(schreibe_anfrage(Inhalt(i.fach, i.klasse, i.niveaus, fehlend, wunsch, i.standards, i.vorlagen), art), fehlend)
            titel = titel or titel2
            # Nachgelieferte Folien kommen vor die Zusammenfassung am Schluss.
            ende = len(teile) - 1 if art is FOLIEN and teile and teile[-1].art == "merke" else len(teile)
            teile = teile[:ende] + weitere + teile[ende:]
        except Fehler:
            if not teile:
                raise
    if not teile:
        raise Fehler(txt("Das Modell hat zweimal keine brauchbaren Aufgaben geliefert. Ein anderes Modell oder ein klarerer Wunsch hilft meist."))
    angaben = {"titel": titel or teile[0].titel, "fach": i.fach, "klasse": i.klasse, "niveaus": i.niveaus, "wunsch": i.wunsch, "standards": i.standards,
               "vorlagen": [f"{t.pfad.name}: {t.titel}" for t in v.vorlagen], "erstellt": datetime.now().astimezone().isoformat(timespec="seconds")}
    werk = Foliensatz(**angaben, folien=teile) if art is FOLIEN else Blatt(**angaben, aufgaben=teile)
    fehlend = fehlen()
    if not fehlend:
        ein.schreibe_json(speicher, werk.model_dump())
    return Ergebnis(werk, kosten, geschaetzt, False, fehlend)


def _lies(typ: type[T], datei: Path) -> T:
    try:
        return typ.model_validate_json(datei.read_text("utf-8"))
    except OSError:
        raise Fehler(txt("{datei} gibt es nicht.", datei=datei)) from None
    except ValidationError as x:
        f = x.errors()[0]
        raise Fehler(txt("{datei} ist fehlerhaft bei {ort}: {grund}", datei=datei, ort=' > '.join(map(str, f['loc'])) or 'JSON', grund=f['msg'])) from None


def lies_blatt(datei: Path) -> Blatt:
    b = _lies(Blatt, datei)
    if any(n not in a.niveaus for a in b.aufgaben for n in b.niveaus):
        raise Fehler(txt("In {datei} fehlt bei einer Aufgabe ein Niveau.", datei=datei))
    return b


def lies_folien(datei: Path) -> Foliensatz:
    return _lies(Foliensatz, datei)


def fertige(unterricht: Path) -> list[Path]:
    """Ordner aller Arbeitsblätter und Folien, neueste zuerst."""
    dateien = [p for name in (BLATTDATEI, FOLIENDATEI) for p in (unterricht / "material").glob(f"*/{name}")]
    return [p.parent for p in sorted(dateien, key=lambda p: p.stat().st_mtime, reverse=True)]


def lege_ab(b: Blatt | Foliensatz, unterricht: Path) -> Path:
    """Neuer Ordner je Arbeitsblatt oder Foliensatz; vorhandene werden nie überschrieben."""
    name = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|$\x00-\x1f]', " ", b.titel)).strip(" .")[:80] or "Arbeitsblatt"
    for n in range(1, 1000):
        ordner = unterricht / "material" / (name if n == 1 else f"{name} ({n})")
        try:
            ordner.mkdir(parents=True)
        except FileExistsError:
            continue
        ein.schreibe_json(ordner / (FOLIENDATEI if isinstance(b, Foliensatz) else BLATTDATEI), b.model_dump())
        return ordner
    raise Fehler(txt("Es gibt schon zu viele Ordner mit dem Namen „{name}“.", name=name))
