"""Verteilt einen Foliensatz auf einzelne Seiten. PowerPoint und PDF entstehen beide aus diesen Seiten und stimmen deshalb überein."""

import re
from dataclasses import dataclass, field
from math import ceil

from .modelle import Folie, Foliensatz, Item, Niveau
from .rechnen import nachrechnen
from .texte import txt

# Maße in cm für das Format 16:9. Beide Ausgaben benutzen sie.
BREITE, HOEHE, RAND = 33.867, 19.05, 2.0
OBEN, INNEN = 4.2, 13.2
ABSTAND = 0.7
ANWEISUNG = 2.6
SCHRIFT, SCHRIFT_KLEIN = 28, 24


@dataclass
class Spalte:
    niveau: Niveau
    zeilen: list[str]


@dataclass
class Seite:
    titel: str
    # Nummer der Folie im Foliensatz, aus der die Seite entstand; None bei der Titelseite
    quelle: int | None = None
    untertitel: str = ""
    zeilen: list[str] = field(default_factory=list)
    spalten: list[Spalte] = field(default_factory=list)
    notiz: str = ""


def seiten(s: Foliensatz) -> list[Seite]:
    aus = [Seite(s.titel, untertitel=" · ".join(filter(None, [s.fach, f"Klasse {s.klasse}" if s.klasse else ""])))]
    for i, f in enumerate(s.folien):
        if f.art == "aufgaben":
            aus += _aufgabenseiten(f, i, f.titel, lambda a: a.f, " ".join(f.punkte), f.notiz)
            aus += _aufgabenseiten(f, i, f"Lösungen: {f.titel}", lambda a: a.l, "", "")
        else:
            aus += [Seite(f.titel, i, zeilen=z, notiz=f.notiz if k == 0 else "") for k, z in enumerate(_verteile(f.punkte, BREITE - 2 * RAND - 1.2, INNEN, SCHRIFT))]
    return aus


def _aufgabenseiten(f: Folie, quelle: int, titel: str, text, anweisung: str, notiz: str) -> list[Seite]:
    def nummeriert(liste: list[Item]) -> list[str]:
        return [f"{chr(97 + k)}) {text(a)}" if len(liste) > 1 else text(a) for k, a in enumerate(liste)]

    if anweisung and _hoehe(anweisung, BREITE - 2 * RAND, SCHRIFT_KLEIN) > ANWEISUNG:
        # Eine lange Arbeitsanweisung bekommt eine eigene Seite.
        vorweg = [Seite(titel, quelle, zeilen=z, notiz=notiz if k == 0 else "") for k, z in enumerate(_verteile([anweisung], BREITE - 2 * RAND - 1.2, INNEN, SCHRIFT))]
        return vorweg + _aufgabenseiten(f, quelle, titel, text, "", "")
    platz = INNEN - (ANWEISUNG if anweisung else 0) - 2.6
    je_niveau = {n: _verteile(nummeriert(liste), spaltenbreite(len(f.aufgaben)) - 1.2, platz, SCHRIFT_KLEIN) for n, liste in f.aufgaben.items()}
    anzahl = max(len(v) for v in je_niveau.values())
    return [Seite(titel, quelle, zeilen=[anweisung] if anweisung else [], notiz=notiz if k == 0 else "",
                  spalten=[Spalte(n, v[k] if k < len(v) else []) for n, v in je_niveau.items()]) for k in range(anzahl)]


def spaltenbreite(anzahl: int) -> float:
    return (BREITE - 2 * RAND - ABSTAND * (anzahl - 1)) / anzahl


_STUECK = re.compile(r"\$[^$\n]+\$|[^\s$]+|\$|\s+")


def _breite(stueck: str, schrift: int) -> float:
    if len(stueck) > 2 and stueck[0] == stueck[-1] == "$":
        # Von einem Bruch zählt nur der breitere Teil.
        stueck = re.sub(r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: max(m[1], m[2], key=len) + "  ", stueck[1:-1])
        stueck = re.sub(r"\\[A-Za-z]+", "xx", stueck).translate({ord(z): None for z in "{}"})
        stueck = re.sub(r"([-+=<>:])", r" \1 ", stueck)
    return len(stueck) * schrift * 0.0353 * 0.53


def _hoehe(text: str, breite: float, schrift: int) -> float:
    """Geschätzte Höhe eines Absatzes in cm. Lieber etwas zu viel, damit nichts über den Rand läuft."""
    # Je Zeile, ob sie einen Bruch enthält; solche Zeilen sind etwa doppelt so hoch.
    zeilen, x = [False], 0.0
    for t in _STUECK.findall(text):
        if "\n" in t:
            zeilen, x = zeilen + [False] * t.count("\n"), 0.0
            continue
        b = _breite(t, schrift)
        if x and x + b > breite and not t.isspace():
            zeilen, x = [*zeilen, False], 0.0
        zeilen += [False] * (ceil(b / breite) - 1)
        zeilen[-1] |= "frac" in t
        x += b
    return sum(2.2 if bruch else 1.25 for bruch in zeilen) * schrift * 0.0353 + 0.45


def _verteile(absaetze: list[str], breite: float, platz: float, schrift: int) -> list[list[str]]:
    aus: list[list[str]] = [[]]
    frei = platz
    for a in absaetze:
        for teil in _teile(a, breite, platz, schrift):
            h = _hoehe(teil, breite, schrift)
            if aus[-1] and h > frei:
                aus.append([])
                frei = platz
            aus[-1].append(teil)
            frei -= h
    return aus


def _teile(text: str, breite: float, platz: float, schrift: int) -> list[str]:
    """Zerlegt einen Absatz, der allein nicht auf eine Seite passt, zwischen zwei Wörtern. Formeln bleiben ganz."""
    if _hoehe(text, breite, schrift) <= platz:
        return [text]
    aus, bisher = [], ""
    for t in _STUECK.findall(text):
        if bisher.strip() and _hoehe(bisher + t, breite, schrift) > platz:
            aus.append(bisher.strip())
            bisher = ""
        bisher += t
    return [*aus, bisher.strip()] if bisher.strip() else aus


def nummern(s: Foliensatz) -> list[int]:
    """Für jede Folie die Nummer der Seite, auf der sie beginnt."""
    alle = [p.quelle for p in seiten(s)]
    return [alle.index(i) + 1 for i in range(len(s.folien))]


def falsche_ergebnisse(s: Foliensatz) -> list[str]:
    return [txt("Folie {nummer}, Niveau {niveau}, {teil})", nummer=nr, niveau=n, teil=chr(97 + k)) for nr, f in zip(nummern(s), s.folien, strict=True)
            for n, liste in f.aufgaben.items() for k, a in enumerate(liste) if nachrechnen(a.f, a.l) is False]
