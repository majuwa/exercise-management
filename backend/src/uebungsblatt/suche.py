"""Findet passende Aufgaben und Standards auf diesem Computer.

Immer verglichen werden Wortstämme und Teile zusammengesetzter Wörter. So passt „Bruchrechnung“ zu „Brüche addieren“
und „Dezimalbruch“ zu „Bruch“, obwohl kein Wort gleich ist. Dazu kann die Ähnlichkeit der Bedeutung aus bedeutung.py kommen.
"""

import math
import re
from collections import Counter
from collections.abc import Sequence
from os.path import commonprefix

_UMLAUTE = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"})
_FUELL = frozenset(
    ["aber", "alle", "allen", "als", "also", "auch", "auf", "aus", "bei", "bis", "das", "dass", "dem", "den", "der", "des", "die", "dies", "diese", "dieser", "durch", "ein", "eine", "einem", "einen", "einer", "eines", "fur", "hat", "ich", "ihr", "ihre", "ist", "kann", "man", "mit", "nach", "nicht", "nur", "oder", "ohne", "sich", "sie", "sind", "uber", "und", "unter", "vom", "von", "vor", "was", "wer", "wie", "wird", "zum", "zur", "aufgabe", "aufgaben", "ubung", "ubungen", "thema", "arbeitsblatt", "blatt", "klasse", "bitte", "neue", "neues", "neuen", "mochte", "soll", "sollen", "erstelle", "niveau", "schuler", "schulerinnen", "berechne", "berechnen", "rechne", "rechnen", "konnen", "verschiedene", "zwischen", "einfache", "einfachen", "schwierige", "leichte", "beispiel", "wort", "name", "datum"]
)


def _stamm(wort: str) -> str:
    for endung in ("ungen", "ung", "en", "er", "es", "em", "e", "n", "s"):
        if wort.endswith(endung) and len(wort) - len(endung) >= 4:
            return wort[:-len(endung)]
    return wort


def _worte(text: str) -> Counter[str]:
    text = re.sub(r"\\[A-Za-z]+", lambda m: " bruch " if m[0] == "\\frac" else " ", text)
    return Counter(_stamm(w) for w in re.findall(r"[a-z]{3,}", text.lower().translate(_UMLAUTE)) if w not in _FUELL)


def _naehe(a: str, b: str) -> float:
    if a == b:
        return 1.0
    kurz, lang = sorted((a, b), key=len)
    # „Bruchrechnung“ soll nicht jede „Rechnung“ finden.
    if len(kurz) < 4 or kurz == "rechn":
        return 0.0
    if lang.startswith(kurz) or lang.endswith(kurz):
        return 0.8
    if len(kurz) >= 5 and kurz in lang:
        return 0.6
    gleich = len(commonprefix((a, b)))
    return 0.6 if gleich >= 5 and gleich >= 0.7 * len(kurz) else 0.0


def rangfolge(frage: str, texte: Sequence[str]) -> list[tuple[int, float]]:
    """(Index, Wert) nach Ähnlichkeit, bester zuerst (BM25). Texte ohne Treffer fehlen."""
    dok = [_worte(t) for t in texte]
    wortschatz = {w for d in dok for w in d}
    mittel = sum(d.total() for d in dok) / max(len(dok), 1) or 1
    werte = [0.0] * len(dok)
    for q in _worte(frage):
        nah = {w: n for w in wortschatz if (n := _naehe(q, w))}
        tf = [sum(nah[w] * k for w, k in d.items() if w in nah) for d in dok]
        df = sum(x > 0 for x in tf)
        idf = math.log(1 + (len(dok) - df + 0.5) / (df + 0.5))
        for i, n in enumerate(tf):
            werte[i] += idf * n * 2.2 / (n + 1.2 * (0.25 + 0.75 * dok[i].total() / mittel))
    return sorted(((i, w) for i, w in enumerate(werte) if w > 0), key=lambda x: (-x[1], x[0]))


# Die Bedeutung zählt mehr. Die Wörter helfen bei Namen und Fachbegriffen, die das Sprachmodell nicht kennt.
ANTEIL_BEDEUTUNG = 0.8
# Darunter ist die Ähnlichkeit Zufall.
MINDESTWERT = 0.1


def verbinde(worte: list[tuple[int, float]], bedeutung: Sequence[float]) -> list[tuple[int, float]]:
    """Eine Rangfolge aus der Wortsuche und der Nähe der Bedeutung (0 bis 1 je Text)."""
    bester = worte[0][1] if worte else 1
    wort = dict(worte)
    werte = [ANTEIL_BEDEUTUNG * b + (1 - ANTEIL_BEDEUTUNG) * wort.get(i, 0) / bester for i, b in enumerate(bedeutung)]
    return sorted(((i, w) for i, w in enumerate(werte) if w >= MINDESTWERT), key=lambda x: (-x[1], x[0]))
