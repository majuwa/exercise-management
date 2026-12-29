"""KI-Prüfung fertiger Arbeitsblätter, Klassenarbeiten und Folien: Anfrage, Befunde lesen, übernehmen und verwerfen."""

import hashlib
from collections.abc import Iterator

from . import folien
from .einstellungen import Einstellungen
from .ki import BLATT, FOLIEN, KLASSENARBEIT, Art, Modell, lies_objekt, objekt, schaetze, schreibe_kopf, schreibe_rahmen
from .modelle import Aufgabe, Befund, Blatt, Folie, Foliensatz, Item, Niveau
from .rechnen import nachrechnen
from .texte import txt

HOECHSTENS = 15  # steht auch in REGELN

# Die feste Form der Antwort. Worauf geprüft wird, steht in den Beschreibungen darunter, die die Lehrkraft ändern kann.
REGELN = """Du prüfst Unterrichtsmaterial für die Sekundarstufe I in Baden-Württemberg, das eine KI geschrieben hat. Gehe davon aus, dass es Fehler enthält, und suche sie. Antworte nur mit JSON nach Schema, auf Deutsch (Fremdsprachenunterricht: neu in der Fremdsprache).
- rechnung: Löse zuerst jede Teilaufgabe selbst, nur kurz das Ergebnis. Schreibe nicht aus den Lösungen ab. Vergleiche erst danach.
- befunde: nur echte Mängel, wichtigste zuerst, höchstens 15. Kein Lob, keine Geschmacksfragen. Ohne Mängel eine leere Liste.
- nr = Nummer der Aufgabe oder Folie, 0 = das Ganze. niveau = betroffenes Niveau, sonst "alle". teil = Nummer in der Klammer, sonst 0.
- feld = was geändert werden muss, "sonst" bei allem anderen.
- problem: ein Satz, der sagt, was falsch ist und warum.
- neu: vollständiger verbesserter Text für genau dieses Feld, ohne Nummer davor, Formeln als LaTeX zwischen $...$, Lücken als ___. "" wenn das Feld allein den Mangel nicht behebt."""

BESCHREIBUNG_BLATT = """Prüfe so streng wie eine Fachlehrkraft, die das Blatt morgen einsetzen muss. Suche nach:
- fachlichen Fehlern und Aufgaben, die mehrdeutig oder nicht lösbar sind
- Aufgaben, die nicht zu Standards, Klasse oder Wunsch passen
- falscher Schwierigkeit: G zu schwer, E zu leicht, kein Unterschied zwischen den Niveaus
- unklarer Sprache, fehlenden Angaben und Verweisen auf Bilder, die es nicht gibt"""

BESCHREIBUNG_ARBEIT = """Prüfe so streng wie eine Fachlehrkraft, die danach Noten geben muss. Suche nach:
- fachlichen Fehlern und Aufgaben, die mehrdeutig oder nicht lösbar sind
- Aufgaben, die nicht zu Standards, Klasse oder Wunsch passen oder andere Hilfsmittel brauchen
- falscher Schwierigkeit, vor allem zu schwer für G, und zu viel oder zu wenig für die Arbeitszeit
- Punkten, die nicht zum Aufwand passen, und unklarer Verteilung der Punkte
- Lösungen oder Tipps, die in einer Aufgabe verraten werden"""

BESCHREIBUNG_LOESUNGEN = """Vergleiche jede Lösung mit deinem eigenen Ergebnis. Suche nach:
- falschen Ergebnissen, auch bei Textaufgaben
- unvollständigen Lösungen und weiteren richtigen Antworten, die fehlen
- fehlenden Einheiten, nicht gekürzten Brüchen und falschem Runden
- Lösungen, die nicht zur Frage passen"""

BESCHREIBUNG_FOLIEN = """Prüfe so streng wie eine Fachlehrkraft, die die Stunde morgen halten muss. Suche nach:
- fachlichen Fehlern in Erklärungen, Beispielen und Merksätzen
- Schritten, die fehlen oder nicht aufeinander aufbauen
- Aufgaben, die mehrdeutig sind, nicht zum Erklärten oder nicht zum Niveau passen
- Text, der für die Klasse zu schwer oder für eine Folie zu lang ist"""

FELDER_BLATT = ("titel", "auftrag", "zusatz", "frage", "loesung", "sonst")
FELDER_FOLIEN = ("titel", "punkt", "notiz", "frage", "loesung", "sonst")

Werk = Blatt | Foliensatz


def _regeln(e: Einstellungen, was: Art) -> str:
    name, inhalt = {
        BLATT.name: ("Arbeitsblatt", e.pruefung_blatt or BESCHREIBUNG_BLATT),
        KLASSENARBEIT.name: ("Klassenarbeit", e.pruefung_arbeit or BESCHREIBUNG_ARBEIT),
        FOLIEN.name: ("Folien", e.pruefung_folien or BESCHREIBUNG_FOLIEN),
    }[was.name]
    return f"{REGELN}\n\n{name}:\n{inhalt}\n\nLösungen:\n{e.pruefung_loesungen or BESCHREIBUNG_LOESUNGEN}"


def _art(e: Einstellungen, was: Art) -> Art:
    """Die Prüfung von etwas, das mit der Art „was“ erzeugt wurde."""
    text, zahl = {"type": "string"}, {"type": "integer"}
    felder = FELDER_FOLIEN if was is FOLIEN else FELDER_BLATT

    def schema(niveaus: list[Niveau]) -> dict:
        befund = objekt(nr=zahl, niveau={"type": "string", "enum": [*niveaus, "alle"]}, teil=zahl, feld={"type": "string", "enum": list(felder)}, problem=text, neu=text)
        # Die eigene Rechnung steht vorn, damit das Modell vor dem Urteil rechnet.
        return objekt(rechnung=text, befunde={"type": "array", "items": befund})

    # lies und stueck braucht nur das Erzeugen; die Befunde liest lies_befunde.
    return Art("pruefung", _regeln(e, was), schema, lambda *_: ("", []), ("", ""), lambda teile, _: 400 + teile * 30)


def pruefart(e: Einstellungen, werk: Werk) -> Art:
    return _art(e, FOLIEN if isinstance(werk, Foliensatz) else KLASSENARBEIT if werk.arbeit else BLATT)


def schaetze_vorab(e: Einstellungen, art: Art, anfrage: str, anzahl: int, niveaus: list[Niveau], m: Modell) -> tuple[float, float]:
    """(erwartete, höchste) Kosten der Prüfung von etwas, das es noch nicht gibt."""
    p = _art(e, art)
    # Etwa drei Teilaufgaben je Niveau; bei Folien meist auf einer einzigen Aufgabenfolie.
    teile = 3 * len(niveaus) * (1 if art is FOLIEN else anzahl)
    _, _, erwartet, hoechstens = schaetze(anfrage, p, teile, niveaus, m)
    laenge = art.laenge(anzahl, len(niveaus))
    return erwartet + laenge * m.preis_ein, hoechstens + 3 * laenge * m.preis_ein


# --- Anfrage ---

def _teile(werk: Werk) -> list[Aufgabe] | list[Folie]:
    return werk.folien if isinstance(werk, Foliensatz) else werk.aufgaben


def _items(t: Aufgabe | Folie) -> Iterator[tuple[Niveau, list[Item]]]:
    if isinstance(t, Folie):
        yield from t.aufgaben.items()
    else:
        yield from ((n, teil.items) for n, teil in t.niveaus.items())


def zahl_teile(werk: Werk) -> int:
    return sum(len(liste) for t in _teile(werk) for _, liste in _items(t))


def schreibe_anfrage(werk: Werk) -> str:
    """Erst alle Aufgaben, dann alle Lösungen: So löst das Modell selbst, bevor es vergleicht."""
    ist_folien = isinstance(werk, Foliensatz)
    aus = [*schreibe_kopf(werk.fach, werk.klasse, werk.niveaus, werk.standards), f"Wunsch der Lehrkraft: {werk.wunsch.strip()}", f"Titel: {werk.titel}"]
    arbeit = None if ist_folien else werk.arbeit
    if arbeit:
        aus.append(schreibe_rahmen(arbeit))
    loesungen, punkte = [], []
    for nr, t in enumerate(_teile(werk), 1):
        if isinstance(t, Folie):
            zeilen = [f"Folie {nr} ({t.art}): {t.titel}", *(f"punkt ({k}) {p}" for k, p in enumerate(t.punkte, 1)), *([f"notiz: {t.notiz}"] if t.notiz else [])]
        else:
            zeilen = [f"Aufgabe {nr}: {t.titel}", f"auftrag: {t.auftrag}", *(f"[{n}] zusatz: {teil.zusatz}" for n, teil in t.niveaus.items() if teil.zusatz)]
            # Damit die Prüfung nicht bemängelt, was auf dem Blatt zu sehen ist.
            if t.bild:
                zeilen.append(f"Bild bei der Aufgabe: {t.bildtext or 'von der Lehrkraft eingefügt'}")
            zeilen += [f"[{n}] Zeichnung {teil.figur.art}: Werte {teil.figur.werte}{f', Namen {teil.figur.namen}' if teil.figur.namen else ''}" for n, teil in t.niveaus.items() if teil.figur]
        zeilen += [f"[{n}] ({k}) {a.f}" for n, liste in _items(t) for k, a in enumerate(liste, 1)]
        aus.append("\n".join(zeilen))
        if l := [f"[{n}] ({k}) {a.l}" for n, liste in _items(t) for k, a in enumerate(liste, 1)]:
            loesungen.append("\n".join([f"{'Folie' if ist_folien else 'Aufgabe'} {nr}", *l]))
        if arbeit:
            # Eigener Abschnitt, damit die Punkte nicht in einem Vorschlag für Frage oder Lösung landen.
            punkte.append("\n".join([f"Aufgabe {nr}", *(f"[{n}] ({k}) {a.p}{f': {a.b}' if a.b else ''}" for n, liste in _items(t) for k, a in enumerate(liste, 1))]))
    return "\n\n".join([*aus, *(["Lösungen:", *loesungen] if loesungen else []), *(["Punkte:", *punkte] if punkte else [])])


def stand(werk: Werk) -> str:
    return hashlib.sha256(schreibe_anfrage(werk).encode()).hexdigest()


# --- Befunde ---

def _stelle(werk: Werk, b: Befund) -> tuple[object, str | int] | None:
    """Objekt und Name oder Nummer, unter denen der beanstandete Text steht. None, wenn es die Stelle nicht gibt."""
    alle = _teile(werk)
    if not 1 <= b.nr <= len(alle):
        return None
    t = alle[b.nr - 1]
    if b.feld == "titel" or (b.feld == "auftrag" and isinstance(t, Aufgabe)) or (b.feld == "notiz" and isinstance(t, Folie)):
        return t, b.feld
    if b.feld == "punkt" and isinstance(t, Folie) and 1 <= b.teil <= len(t.punkte):
        return t.punkte, b.teil - 1
    if b.feld == "zusatz" and isinstance(t, Aufgabe) and b.niveau in t.niveaus:
        return t.niveaus[b.niveau], "zusatz"
    if b.feld in ("frage", "loesung"):
        liste = dict(_items(t)).get(b.niveau, [])
        if 1 <= b.teil <= len(liste):
            return liste[b.teil - 1], "f" if b.feld == "frage" else "l"
    return None


def _text(werk: Werk, b: Befund) -> str | None:
    if not (s := _stelle(werk, b)):
        return None
    wo, name = s
    return wo[name] if isinstance(name, int) else getattr(wo, name)


def lies_befunde(roh: str, werk: Werk) -> list[Befund] | None:
    """Prüft jeden Befund einzeln. None, wenn die Antwort nicht lesbar ist; das ist etwas anderes als „keine Mängel“."""
    liste = lies_objekt(roh).get("befunde")
    if not isinstance(liste, list):
        return None
    aus = []
    for x in liste[:HOECHSTENS]:
        if isinstance(x, dict) and (b := _lies_befund(x, werk)):
            aus.append(b)
    # Lauter unbrauchbare Einträge dürfen nicht wie „keine Mängel“ aussehen.
    return aus if aus or not liste else None


def _lies_befund(x: dict, werk: Werk) -> Befund | None:
    def ganz(name: str) -> int:
        return x[name] if type(x.get(name)) is int else 0

    def text(name: str) -> str:
        return x[name].strip() if isinstance(x.get(name), str) else ""

    if not text("problem"):
        return None
    nr = ganz("nr") if 1 <= ganz("nr") <= len(_teile(werk)) else 0
    niveau = x.get("niveau") if x.get("niveau") in werk.niveaus else None
    b = Befund(nr=nr, niveau=niveau, teil=max(ganz("teil"), 0), problem=text("problem"))
    if x.get("feld") in (FELDER_FOLIEN if isinstance(werk, Foliensatz) else FELDER_BLATT):
        b.feld = x["feld"]
    alt = _text(werk, b)
    if alt is None:
        # Ohne genaue Stelle bleibt ein allgemeiner Hinweis zur Aufgabe oder zum Ganzen.
        return b.model_copy(update={"feld": "sonst", "teil": 0})
    b.alt, b.neu = alt, text("neu")
    if b.neu == alt or not _rechnet_richtig(werk, b):
        b.neu = ""
    return b


def _rechnet_richtig(werk: Werk, b: Befund) -> bool:
    """False, wenn die App nachrechnen kann und der Vorschlag nicht aufgeht."""
    if b.feld not in ("frage", "loesung"):
        return True
    item = _stelle(werk, b)[0]
    return nachrechnen(*((b.neu, item.l) if b.feld == "frage" else (item.f, b.neu))) is not False


def offene(werk: Werk) -> list[Befund]:
    """Befunde, deren Text noch unverändert an seiner Stelle steht."""
    return [b for b in werk.pruefung.befunde if b.feld == "sonst" or _text(werk, b) == b.alt] if werk.pruefung else []


def verwirf(werk: Werk, b: Befund) -> Werk:
    neu = werk.model_copy(deep=True)
    neu.pruefung.befunde.remove(b)
    return neu


def uebernimm(werk: Werk, b: Befund) -> Werk:
    neu = verwirf(werk, b)
    wo, name = _stelle(neu, b)
    if isinstance(name, int):
        wo[name] = b.neu
    else:
        setattr(wo, name, b.neu)
    if not geaendert(werk):
        # Der Vorschlag stammt aus der Prüfung selbst und gilt nicht als spätere Änderung.
        neu.pruefung.stand = stand(neu)
    return neu


def ohne_teil(werk: Werk, i: int) -> Werk:
    """Löscht eine Aufgabe oder Folie (ab 0 gezählt). Die übrigen Befunde zeigen weiter auf ihre Stelle."""
    neu = werk.model_copy(deep=True)
    del _teile(neu)[i]
    if neu.pruefung:
        neu.pruefung.befunde = [b.model_copy(update={"nr": b.nr - (b.nr > i + 1)}) for b in neu.pruefung.befunde if b.nr != i + 1]
    return neu


def ort(werk: Werk, b: Befund) -> str:
    """Die Stelle in Worten, zum Beispiel „Aufgabe 1, Niveau G, b), Lösung“."""
    if not b.nr:
        return txt("Insgesamt")
    ist_folien = isinstance(werk, Foliensatz)
    aus = [txt("Folie {nummer}", nummer=folien.nummern(werk)[b.nr - 1]) if ist_folien else txt("Aufgabe {nummer}", nummer=b.nr)]
    if b.niveau and b.feld in ("zusatz", "frage", "loesung", "sonst"):
        aus.append(txt("Niveau {n}", n=b.niveau))
    if b.feld in ("frage", "loesung"):
        aus.append(f"{chr(96 + b.teil)})")
    name = {"titel": txt("Titel"), "auftrag": txt("Arbeitsanweisung"), "zusatz": txt("Zusatz"), "punkt": txt("Text"), "notiz": txt("Notiz"), "frage": txt("Frage"), "loesung": txt("Lösung")}.get(b.feld)
    return ", ".join([*aus, *([name] if name else [])])


def geaendert(werk: Werk) -> bool:
    """True, wenn sich der Inhalt seit der Prüfung geändert hat."""
    return bool(werk.pruefung) and werk.pruefung.stand != stand(werk)
