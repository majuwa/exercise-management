"""Rechnet einfache Terme mit genauen Brüchen nach."""

import re
from fractions import Fraction


def _wert(quelle: str) -> Fraction | None:
    s = re.sub(r"\\left|\\right|\\[,;! ]|\$", "", quelle).replace("{,}", ",")
    s = re.sub(r"\\[dt]frac", r"\\frac", s)
    s = re.sub(r"\\cdot|\\times|·|×", "*", s)
    s = re.sub(r"\\div|÷|:", "/", s)
    s = re.sub("[−–]", "-", s)
    t = [*re.findall(r"\\frac|\d+(?:[.,]\d+)?|[-+*/^(){}]|\S", s), ""]
    i = 0

    def nimm(z: str) -> bool:
        nonlocal i
        if t[i] == z:
            i += 1
            return True
        return False

    def muss(z: str) -> None:
        if not nimm(z):
            raise ValueError

    def summe() -> Fraction:
        w = produkt()
        while True:
            if nimm("+"):
                w += produkt()
            elif nimm("-"):
                w -= produkt()
            else:
                return w

    def produkt() -> Fraction:
        w = potenz()
        while True:
            if nimm("*"):
                w *= potenz()
            elif nimm("/"):
                w /= potenz()
            else:
                return w

    def potenz() -> Fraction:
        nonlocal i
        minus = nimm("-")
        w = atom()
        if nimm("^"):
            klammer = nimm("{")
            if not re.fullmatch(r"\d", t[i]):
                raise ValueError
            w **= int(t[i])
            i += 1
            if klammer:
                muss("}")
        return -w if minus else w

    def bruch() -> Fraction:
        muss("{")
        z = summe()
        muss("}")
        muss("{")
        n = summe()
        muss("}")
        return z / n

    def atom() -> Fraction:
        nonlocal i
        if nimm("("):
            w = summe()
            muss(")")
            return w
        if nimm("\\frac"):
            return bruch()
        z = t[i]
        # „1.000“ ist im Deutschen eine Tausenderschreibweise: lieber nicht raten.
        if not z[:1].isdigit() or "." in z:
            raise ValueError
        i += 1
        zahl = Fraction(z.replace(",", "."))
        return zahl + bruch() if "," not in z and nimm("\\frac") else zahl

    try:
        w = summe()
        return w if i == len(t) - 1 else None
    except (ValueError, ZeroDivisionError):
        return None


def nachrechnen(frage: str, loesung: str) -> bool | None:
    """True oder False nur, wenn Aufgabe und Lösung eindeutig lesbar sind, sonst None."""
    teile = re.split(r"_{3,}", frage.strip())
    if len(teile) == 2 and teile[1].replace("$", "").strip():
        a, b = _wert(teile[0]), _wert(teile[1])
        z = loesung.replace("$", "").replace(r"\lt", "<").replace(r"\gt", ">").strip()
        if a is None or b is None or z not in ("<", ">", "="):
            return None
        return z == ("<" if a < b else ">" if a > b else "=")
    gleichung = teile[0].replace("$", "").strip()
    if not gleichung.endswith("="):
        return None
    soll, ist = _wert(gleichung[:-1]), _wert(loesung.replace("$", "").split("=")[-1])
    return None if soll is None or ist is None else soll == ist
