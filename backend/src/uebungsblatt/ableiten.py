"""Aus einem fertigen Arbeitsblatt oder einer Klassenarbeit Neues machen: eine zweite Fassung, ein Übungsblatt
zur Vorbereitung oder eine Fassung in einfacher Sprache mit Wortliste. Je Vorgang eine Anfrage."""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from . import bilder as bi
from . import dienst, erzeugen, satz
from . import einstellungen as ein
from .ki import (
    REGELN_ZEICHNUNG,
    Art,
    Modell,
    Zugang,
    lies_antwort,
    lies_objekt,
    mit_figuren,
    mit_zusaetzen,
    objekt,
    schaetze,
    schema,
    schreibe_kopf,
    schreibe_rahmen,
    zeichnungsliste,
)
from .modelle import Aufgabe, Blatt, Fehler, Wort
from .texte import txt

Was = Literal["gruppe", "nachschrieb", "ueben", "einfach", "woerter", "einfach+woerter"]
SPRACHFAECHER = ("deutsch", "englisch", "französisch", "spanisch", "italienisch", "latein", "russisch", "türkisch", "fremdsprache")
BUCHSTABEN = "BCDEF"

_FORM = """Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: Aufgabeninhalt in der Fremdsprache).
- nr = Nummer der Aufgabe in der Vorlage. Gleich viele Teilaufgaben je Niveau, in derselben Reihenfolge.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Dezimalkomma in Formeln als {,}. Sonst reiner Text, kein Markdown."""

REGELN_FASSUNG = f"""Du schreibst eine zweite Fassung von Unterrichtsmaterial für die Sekundarstufe I, damit nicht abgeschrieben werden kann. {_FORM}
- Jede Aufgabe: gleicher Typ, gleiche Schwierigkeit, gleicher Aufwand, aber andere Zahlen, Namen und Kontexte.
- f = Frage, l = vollständige, richtige Lösung; b (falls verlangt) = wofür es die Punkte gibt, passend zu den neuen Werten.
- Steht bei einer Aufgabe ein Bild, behalte die Werte, die das Bild zeigt.
- Rechne jede Lösung nach."""

REGELN_UEBEN = f"""Du schreibst ein Übungsblatt, mit dem sich die Klasse auf die folgende Arbeit vorbereitet. {_FORM.splitlines()[0]}
- Zu jeder Aufgabe der Arbeit eine ähnliche Übungsaufgabe: gleiche Fertigkeit und Schwierigkeit, aber andere Zahlen und Kontexte. Keine Teilaufgabe wörtlich oder mit denselben Zahlen übernehmen.
- auftrag: gemeinsame Arbeitsanweisung. zusatz: nur was ein Niveau zusätzlich braucht, sonst "". zeilen: Schreiblinien je Teilaufgabe.
- items: f = Frage, l = vollständige, richtige Lösung. Keine Nummern davor.
- checkliste: 3 bis 8 kurze Sätze, die mit „Ich kann“ beginnen und zusammen alles abdecken, was die Arbeit verlangt, für die Klasse verständlich.
- Nichts verlangen, was ein Bild braucht. Nur Zeichnungen aus „zeichnungen“ gibt es, falls das Schema sie vorsieht.
- Formeln als LaTeX zwischen $...$, Lücken als ___. Rechne jede Lösung nach."""

_EINFACH = """- Formuliere titel, auftrag, zusatz und jede Frage f in einfacher Sprache: kurze Sätze, bekannte Wörter, keine Nebensätze, wenn möglich Verben im Aktiv.
- Inhalt, Zahlen, Formeln, Lücken und Schwierigkeit der Mathematik oder des Fachs bleiben gleich. Fachbegriffe, die gelernt werden sollen, und zitierte Texte bleiben."""
_WOERTER = """- woerter: die schwierigen Wörter des Blatts (höchstens 20), je mit einer kurzen Erklärung in einfachem Deutsch. Nichts verraten, was zur Lösung gehört."""


@dataclass
class Ableitung:
    """Alles, was vor dem Senden feststeht."""

    was: Was
    ordner: Path
    quelle: Blatt
    art: Art
    anfrage: str
    modell: Modell
    kosten: float
    kosten_max: float
    hinweise: list[str] = field(default_factory=list)


@dataclass
class Abgeleitet:
    werk: Blatt
    ordner: Path
    kosten: float
    geschaetzt: bool
    hinweise: list[str]


def _art(was: Was, q: Blatt) -> Art:
    text, zahl = {"type": "string"}, {"type": "integer"}
    figuren = any(t.figur for a in q.aufgaben for t in a.niveaus.values())
    if was == "ueben":

        def schema_ueben(niveaus):
            return objekt(**schema(niveaus)["properties"], checkliste={"type": "array", "items": text})

        basis = Art("uebung", REGELN_UEBEN, schema_ueben, lies_antwort, ("Aufgabe", "Aufgaben"), lambda *_: 0, True)
        return mit_zusaetzen(basis, figuren, 0)

    sprache = was not in ("gruppe", "nachschrieb")
    einfach, woerter = "einfach" in was, "woerter" in was
    item = {"f": text} if sprache else {"f": text, "l": text} | ({"b": text} if q.arbeit else {})

    def schema_von(niveaus):
        felder: dict[str, Any] = {}
        if not sprache or einfach:
            teil = objekt(zusatz=text, items={"type": "array", "items": objekt(**item)})
            aufgabe = objekt(nr=zahl, titel=text, auftrag=text, niveaus=objekt(**dict.fromkeys(niveaus, teil)))
            felder["aufgaben"] = {"type": "array", "items": aufgabe}
        if woerter:
            felder["woerter"] = {"type": "array", "items": objekt(wort=text, erklaerung=text)}
        if figuren and not sprache:
            felder["zeichnungen"] = zeichnungsliste(niveaus)
        return objekt(**felder)

    if sprache:
        regeln = "\n".join(["Du hilfst Schülerinnen und Schülern, die noch Deutsch lernen oder schwer lesen. " + _FORM, *([_EINFACH] if einfach else []), *([_WOERTER] if woerter else [])])
    else:
        zeichnung = REGELN_ZEICHNUNG.replace("nr = Nummer der Aufgabe in deiner Liste ab 1", "nr = dieselbe nr wie bei der Aufgabe")
        regeln = "\n\n".join([REGELN_FASSUNG, *([zeichnung] if figuren else [])])
    return Art("sprache" if sprache else "fassung", regeln, schema_von, lambda *_: ("", []), ("Aufgabe", "Aufgaben"), lambda *_: 0, True)


def _aufgabentext(nr: int, a: Aufgabe, q: Blatt, mit_bild: bool) -> str:
    zeilen = [f"Aufgabe {nr}: {a.titel}", f"auftrag: {a.auftrag}"]
    if a.bild and mit_bild:
        zeilen.append(f"Bild bei der Aufgabe: {a.bildtext or 'ohne Beschreibung'}")
    for n, t in a.niveaus.items():
        if t.zusatz:
            zeilen.append(f"[{n}] zusatz: {t.zusatz}")
        if t.figur:
            zeilen.append(f"[{n}] Zeichnung {t.figur.art}: {t.figur.werte} {t.figur.namen}")
        zeilen += [f"[{n}] ({k}) {i.f}" + (f" ({i.p} P.)" if q.arbeit else "") for k, i in enumerate(t.items, 1)]
    return "\n".join(zeilen)


def _anfrage(q: Blatt, nummern: list[int], schluss: str, mit_bild: bool = True) -> str:
    aus = [*schreibe_kopf(q.fach, q.klasse, q.niveaus, q.standards), f"Titel: {q.titel}"]
    if q.arbeit:
        aus.append(schreibe_rahmen(q.arbeit))
    aus += [_aufgabentext(nr, q.aufgaben[nr - 1], q, mit_bild) for nr in nummern]
    return "\n\n".join([*aus, schluss])


def _schluss(was: Was, q: Blatt, anzahl: int) -> str:
    return {
        "gruppe": "Schreibe die zweite Fassung (Gruppe B).",
        "nachschrieb": "Schreibe die Fassung zum Nachschreiben.",
        "ueben": f"Erstelle genau {anzahl} Übungsaufgaben und die Checkliste.",
    }.get(was, "Bearbeite alle Aufgaben.")


def _laenge(was: Was, q: Blatt, nummern: list[int]) -> int:
    """Erwartete Token der Antwort, geschätzt nach der wirklichen Größe der Vorlage."""
    zeichen = sum(len(q.aufgaben[nr - 1].model_dump_json()) for nr in nummern)
    zuschlag = 300 if "woerter" in was or was == "ueben" else 0
    if was == "woerter":
        return 600
    return 40 + zeichen // 3 + zuschlag


def _mit_laenge(art: Art, laenge: int) -> Art:
    return Art(art.name, art.regeln, art.schema, art.lies, art.stueck, lambda *_: laenge, True)


def plane(e: ein.Einstellungen, zugang: Zugang, ordner: Path, was: Was) -> Ableitung:
    q = erzeugen.lies_blatt(ordner / erzeugen.BLATTDATEI)
    if was == "gruppe" and q.gruppe not in ("", "A"):
        raise Fehler(txt("Bitte gehe für eine weitere Gruppe von Gruppe A aus."))
    if was == "gruppe" and not [b for b in BUCHSTABEN if b not in q.vergeben]:
        raise Fehler(txt("Von diesem Blatt gibt es schon genug Gruppen."))
    nummern = list(range(1, len(q.aufgaben) + 1))[: 10 if was == "ueben" else None]
    art = _mit_laenge(_art(was, q), _laenge(was, q, nummern))
    anfrage = _anfrage(q, nummern, _schluss(was, q, len(nummern)), was != "ueben")
    modell = erzeugen._waehle_modell(zugang, e.modell)
    hinweise = []
    if "einfach" in was and any(w in q.fach.lower() for w in SPRACHFAECHER):
        hinweise.append(txt("Im Sprachunterricht kann gerade der Wortlaut geprüft werden. Bitte die neue Fassung genau vergleichen."))
    return Ableitung(was, ordner, q, art, anfrage, modell, *schaetze(anfrage, art, len(nummern), q.niveaus, modell)[2:], hinweise)


def erzeuge(e: ein.Einstellungen, a: Ableitung, zugang: Zugang) -> Abgeleitet:
    """Fragt die KI, prüft die Antwort gegen die Vorlage und legt das Ergebnis in einem neuen Ordner ab."""
    q = a.quelle
    # Vor dem Senden, damit ein fehlendes Layout kein Geld kostet.
    dienst.pruefe_layout(e, e.layout)
    stand = {"kosten": 0.0, "geschaetzt": False}

    def sende(anfrage: str, art: Art, anzahl: int) -> str:
        antwort = erzeugen._sende(zugang, a.modell, anfrage, art, anzahl, q.niveaus, e.limit)
        stand["kosten"] += antwort.kosten
        stand["geschaetzt"] |= antwort.geschaetzt
        return antwort.text

    hinweise = list(a.hinweise)
    if a.was == "ueben":
        werk = _uebung(a, sende, hinweise)
    else:
        werk = _fassung(a, zugang, sende, hinweise)
    werk.bilder, werk.pruefung = q.bilder, None
    werk.erstellt = datetime.now().astimezone().isoformat(timespec="seconds")
    ziel = erzeugen.lege_ab(werk, e.pfad)
    bi.kopiere([x.bild for x in werk.aufgaben], a.ordner / "bilder", ziel / "bilder")
    bi.kopiere(werk.bilder, a.ordner / "bilder", ziel / "bilder")
    if a.was == "gruppe":
        # Neu lesen, denn inzwischen kann jemand das Blatt geändert haben. Erst merken, dann setzen.
        alt = erzeugen.lies_blatt(a.ordner / erzeugen.BLATTDATEI)
        alt = alt.model_copy(update={"gruppe": "A", "vergeben": [*alt.vergeben, werk.gruppe]})
        ein.schreibe_json(a.ordner / erzeugen.BLATTDATEI, alt.model_dump())
        satz.setze(alt, a.ordner, e.pfad, e.layout)
    satz.setze(werk, ziel, e.pfad, e.layout)
    return Abgeleitet(werk, ziel, stand["kosten"], stand["geschaetzt"], hinweise)


def _uebung(a: Ableitung, sende, hinweise: list[str]) -> Blatt:
    q = a.quelle
    anzahl = min(len(q.aufgaben), 10)
    roh = sende(a.anfrage, a.art, anzahl)
    _, aufgaben = a.art.lies(roh, q.niveaus, anzahl)
    if not aufgaben:
        raise Fehler(txt("Das Modell hat keine brauchbaren Aufgaben geliefert. Ein anderes Modell hilft meist."))
    if len(aufgaben) < anzahl:
        hinweise.append(txt("{fehlend} Aufgaben waren unvollständig und fehlen.", fehlend=anzahl - len(aufgaben)))
    for x in aufgaben:
        x.bild = x.bildtext = ""
    liste = lies_objekt(roh).get("checkliste")
    checkliste = [s.strip() for s in liste if isinstance(s, str) and s.strip()][:10] if isinstance(liste, list) else []
    if not checkliste:
        hinweise.append(txt("Die Checkliste fehlt in der Antwort."))
    fragen = {i.f for x in q.aufgaben for t in x.niveaus.values() for i in t.items}
    if any(i.f in fragen for x in aufgaben for t in x.niveaus.values() for i in t.items):
        hinweise.append(txt("Mindestens eine Frage steht wortgleich in der Arbeit. Bitte prüfen."))
    return Blatt(titel=q.titel, fach=q.fach, klasse=q.klasse, niveaus=q.niveaus, wunsch=q.wunsch, standards=q.standards, vorlagen=q.vorlagen,
                 aufgaben=aufgaben, erstellt="", checkliste=checkliste, fassung="Übung")


def _signatur(text: str) -> tuple:
    """Was sich beim Umformulieren nicht ändern darf."""
    formeln = re.findall(r"\$[^$\n]+\$", text)
    rest = re.sub(r"\$[^$\n]+\$", " ", text)
    return sorted(formeln), sorted(re.findall(r"\d+(?:[.,]\d+)?", rest)), len(re.findall(r"_{3,}", rest))


def _neue_aufgabe(a: Ableitung, x: dict, nr: int) -> Aufgabe | None:
    """Setzt die Antwort auf die Vorlage. Punkte, Linien und Bild bleiben. None, wenn sie nicht passt."""
    alt = a.quelle.aufgaben[nr - 1]
    fassung = a.was in ("gruppe", "nachschrieb")
    neu = alt.model_dump()
    try:
        neu["titel"], neu["auftrag"] = x["titel"].strip() or alt.titel, x["auftrag"].strip()
        if fassung and alt.auftrag and not neu["auftrag"]:
            return None
        for n, teil in alt.niveaus.items():
            antwort = x["niveaus"][n]
            if len(antwort["items"]) != len(teil.items):
                return None
            neu["niveaus"][n]["zusatz"] = antwort["zusatz"].strip()
            for item, y in zip(neu["niveaus"][n]["items"], antwort["items"], strict=True):
                item["f"] = y["f"]
                if fassung:
                    item["l"] = y["l"]
                    if a.quelle.arbeit:
                        item["b"] = y.get("b", "")
            if fassung and teil.figur:
                neu["niveaus"][n]["figur"] = antwort["figur"]
        return Aufgabe.model_validate(neu)
    except (KeyError, TypeError, AttributeError, ValidationError):
        return None


def _behalte_zahlen(alt: Aufgabe, neu: Aufgabe) -> bool:
    """Stellt jedes Feld wieder her, in dem sich Zahlen, Formeln oder Lücken geändert haben. True, wenn das nötig war."""
    geaendert = False

    def pruefe(wo, quelle, feld: str) -> None:
        nonlocal geaendert
        verschwunden = getattr(quelle, feld).strip() and not getattr(wo, feld).strip()
        if verschwunden or _signatur(getattr(wo, feld)) != _signatur(getattr(quelle, feld)):
            setattr(wo, feld, getattr(quelle, feld))
            geaendert = True

    pruefe(neu, alt, "titel")
    pruefe(neu, alt, "auftrag")
    for n, teil in neu.niveaus.items():
        pruefe(teil, alt.niveaus[n], "zusatz")
        for item, vorher in zip(teil.items, alt.niveaus[n].items, strict=True):
            pruefe(item, vorher, "f")
    return geaendert


def _fassung(a: Ableitung, zugang: Zugang, sende, hinweise: list[str]) -> Blatt:
    q = a.quelle
    fassung = a.was in ("gruppe", "nachschrieb")
    mit_aufgaben = a.was != "woerter"
    alle = list(range(1, len(q.aufgaben) + 1))
    # Brauchbares aus einem früheren, unvollständigen Versuch wird nicht noch einmal bezahlt.
    kennung = hashlib.sha256(json.dumps([zugang.anbieter, a.modell.id, a.was, a.art.regeln, a.art.schema(q.niveaus), a.anfrage,
                                      # Lösungen, Punkte und Bilder stehen nicht in der Anfrage, aber im Ergebnis.
                                      [x.model_dump() for x in q.aufgaben]]).encode()).hexdigest()
    speicher = ein.datenordner() / "speicher" / f"{kennung}.teil.json"
    fertig: dict[int, Aufgabe] = {}
    woerter: list[Wort] = []
    if speicher.exists():
        gemerkt = json.loads(speicher.read_text("utf-8"))
        fertig = {int(k): Aufgabe.model_validate(v) for k, v in gemerkt["aufgaben"].items()}
        woerter = [Wort.model_validate(w) for w in gemerkt["woerter"]]

    for versuch in range(2):
        offen = [nr for nr in alle if nr not in fertig] if mit_aufgaben else []
        if (mit_aufgaben and not offen) or (versuch and not mit_aufgaben):
            break
        teil = offen if mit_aufgaben else alle
        anfrage = a.anfrage if teil == alle else _anfrage(q, teil, _schluss(a.was, q, len(teil)))
        art = _mit_laenge(a.art, _laenge(a.was, q, teil))
        try:
            roh = sende(anfrage, art, len(teil))
        except Fehler:
            if not versuch:
                raise
            break
        daten = lies_objekt(mit_figuren(roh))
        gesehen = set()
        for x in daten.get("aufgaben") if isinstance(daten.get("aufgaben"), list) else []:
            nr = x.get("nr") if isinstance(x, dict) else None
            if type(nr) is int and nr in teil and nr not in gesehen and (neu := _neue_aufgabe(a, x, nr)):
                fertig[nr] = neu
                gesehen.add(nr)
        for w in daten.get("woerter") if isinstance(daten.get("woerter"), list) else []:
            try:
                wort = Wort.model_validate(w)
            except ValidationError:
                continue
            if wort.wort not in {x.wort for x in woerter} and len(woerter) < 20:
                woerter.append(wort)

    if mit_aufgaben and len(fertig) < len(alle):
        # Eine unvollständige zweite Gruppe wäre ungerecht, deshalb wird nichts als Fassung gespeichert.
        if fertig:
            ein.schreibe_json(speicher, {"aufgaben": {str(k): v.model_dump() for k, v in fertig.items()}, "woerter": [w.model_dump() for w in woerter]})
        raise Fehler(txt("Das Modell hat nicht alle Aufgaben brauchbar geliefert. Die brauchbaren sind gemerkt: Beim nächsten Versuch werden nur die fehlenden angefragt."))
    if "woerter" in a.was and not woerter and mit_aufgaben:
        hinweise.append(txt("Das Modell hat keine Wortliste geliefert. Du kannst sie einzeln nachholen mit „Nur Wortliste“."))
    elif "woerter" in a.was and not woerter:
        raise Fehler(txt("Das Modell hat keine Wortliste geliefert. Ein anderes Modell hilft meist."))
    speicher.unlink(missing_ok=True)

    aufgaben = [fertig[nr] if mit_aufgaben else q.aufgaben[nr - 1] for nr in alle]
    if fassung:
        for nr, (alt, neu) in enumerate(zip(q.aufgaben, aufgaben, strict=True), 1):
            if any(x.f == y.f and re.search(r"\d", x.f) for n, t in neu.niveaus.items() for x, y in zip(t.items, alt.niveaus[n].items, strict=True)):
                hinweise.append(txt("Aufgabe {nummer} hat noch Fragen mit denselben Werten wie die Vorlage.", nummer=nr))
            if neu.bild:
                hinweise.append(txt("Aufgabe {nummer} hat ein Bild. Bitte prüfen, ob es zu den neuen Werten passt.", nummer=nr))
    elif mit_aufgaben:
        for nr, (alt, neu) in enumerate(zip(q.aufgaben, aufgaben, strict=True), 1):
            if _behalte_zahlen(alt, neu):
                hinweise.append(txt("Aufgabe {nummer}: Wo sich Zahlen geändert hätten oder Text verschwunden wäre, steht noch der alte Wortlaut.", nummer=nr))

    neu_blatt = q.model_copy(deep=True, update={"aufgaben": aufgaben, "vergeben": [], "woerter": woerter or q.woerter})
    if a.was == "gruppe":
        neu_blatt.gruppe, neu_blatt.fassung = next(b for b in BUCHSTABEN if b not in q.vergeben), ""
    elif a.was == "nachschrieb":
        neu_blatt.gruppe, neu_blatt.fassung = "", "Nachschreibarbeit" if q.arbeit else "Neue Fassung"
    else:
        neu_blatt.fassung = "einfache Sprache" if "einfach" in a.was else "Wortliste"
    return neu_blatt
