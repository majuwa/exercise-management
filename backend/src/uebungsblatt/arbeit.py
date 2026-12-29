"""Klassenarbeiten: Punkte zusammenzählen und Notengrenzen berechnen. Ohne KI."""

import re
from itertools import pairwise

from .modelle import Aufgabe, Blatt, Fehler, Niveau
from .texte import txt


def lies_schluessel(text: str) -> list[int]:
    """Fünf Prozentwerte für die Noten 1 bis 5, zum Beispiel „90, 70, 50, 30, 10“. Leer heißt: ohne Noten."""
    teile = [t for t in re.split(r"[\s,;%]+", text) if t]
    werte = [int(t) for t in teile if t.isdecimal()]
    if teile and (len(werte) != len(teile) or len(werte) != 5 or werte[0] > 100 or werte[-1] < 1 or any(a <= b for a, b in pairwise(werte))):
        raise Fehler(txt("Der Notenschlüssel braucht fünf fallende ganze Zahlen von 100 bis 1, zum Beispiel 90, 70, 50, 30, 10. Leer heißt: ohne Noten."))
    return werte


def zeige_schluessel(werte: list[int]) -> str:
    return ", ".join(map(str, werte))


def punkte_aufgabe(a: Aufgabe, n: Niveau) -> int:
    return sum(i.p for i in a.niveaus[n].items)


def punkte(b: Blatt, n: Niveau) -> int:
    return sum(punkte_aufgabe(a, n) for a in b.aufgaben)


def notengrenzen(schluessel: list[int], gesamt: int) -> list[float]:
    """Ab wie vielen Punkten es die Noten 1 bis 5 gibt, aufgerundet auf halbe Punkte."""
    return [-(-prozent * gesamt // 50) / 2 for prozent in schluessel]


def punktezeile(b: Blatt) -> str:
    """Arbeitszeit und Punkte einer Klassenarbeit, zum Vergleichen der Niveaus."""
    return txt("{minuten} Minuten. Punkte: {punkte}", minuten=b.arbeit.minuten, punkte=" · ".join(f"{n} {punkte(b, n)}" for n in b.niveaus))
