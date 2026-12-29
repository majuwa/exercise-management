"""Formeln umwandeln: Word/PowerPoint (OMML) nach LaTeX beim Einlesen, LaTeX nach Typst und OMML beim Setzen."""

import re

from lxml import etree

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"

_ZEICHEN = {
    "\\": r"\backslash ", "{": r"\{", "}": r"\}", "$": r"\$", "%": r"\%", "#": r"\#", "&": r"\&", "_": r"\_",
    "−": "-", "–": "-", "×": r"\times ", "·": r"\cdot ", "⋅": r"\cdot ", "∙": r"\cdot ", "÷": ":", "∶": ":",
    "≤": r"\le ", "≥": r"\ge ", "≠": r"\ne ", "≈": r"\approx ", "π": r"\pi ", "α": r"\alpha ", "β": r"\beta ",
    "γ": r"\gamma ", "δ": r"\delta ", "°": r"^\circ ", "∞": r"\infty ", "…": r"\dots ", "\u00a0": " ",
}
_FUNKTIONEN = {"sin", "cos", "tan", "log", "ln", "lg", "exp", "min", "max", "lim"}


def omml_nach_latex(el) -> str:
    return re.sub(r"\s+", " ", _omml(el)).strip()


def _omml(el) -> str:
    if not isinstance(el.tag, str):
        return ""
    name = el.tag.removeprefix(M)

    def alles(e) -> str:
        return "".join(_omml(k) for k in e)

    def kind(n: str) -> str:
        k = el.find(M + n)
        return "" if k is None else alles(k).strip()

    def eig(gruppe: str, n: str) -> str | None:
        k = el.find(f"{M}{gruppe}/{M}{n}")
        return None if k is None else k.get(M + "val", "")

    if name == "r":
        t = "".join(x.text or "" for x in el.findall(M + "t"))
        if t.strip() in _FUNKTIONEN:
            return f"\\{t.strip()} "
        return re.sub(r"(\d),(?=\d)", r"\1{,}", "".join(_ZEICHEN.get(z, z) for z in t))
    if name == "f":
        return f"{kind('num')}/{kind('den')}" if eig("fPr", "type") == "lin" else f"\\frac{{{kind('num')}}}{{{kind('den')}}}"
    if name in ("sSup", "sSub", "sSubSup"):
        unten = f"_{{{kind('sub')}}}" if name != "sSup" else ""
        oben = f"^{{{kind('sup')}}}" if name != "sSub" else ""
        return f"{{{kind('e')}}}{unten}{oben}"
    if name == "rad":
        return f"\\sqrt[{kind('deg')}]{{{kind('e')}}}" if kind("deg") else f"\\sqrt{{{kind('e')}}}"
    if name == "d":
        def klammer(z: str | None, sonst: str) -> str:
            k = sonst if z is None else z
            return "." if k == "" else "\\" + k if k in "{}" else k
        innen = (eig("dPr", "sepChr") or "|").join(alles(e).strip() for e in el.findall(M + "e"))
        return f"\\left{klammer(eig('dPr', 'begChr'), '(')}{innen}\\right{klammer(eig('dPr', 'endChr'), ')')}"
    if name == "nary":
        z = {"∑": r"\sum", "∏": r"\prod", "∫": r"\int"}.get(eig("naryPr", "chr") or "∫", r"\int")
        return z + (f"_{{{kind('sub')}}}" if kind("sub") else "") + (f"^{{{kind('sup')}}}" if kind("sup") else "") + " " + kind("e")
    if name == "bar":
        return f"\\overline{{{kind('e')}}}"
    if name == "acc":
        return f"\\vec{{{kind('e')}}}" if eig("accPr", "chr") == "\u20d7" else f"\\overline{{{kind('e')}}}"
    if name.endswith("Pr"):
        return ""
    return alles(el)


# LaTeX wird zuerst in eine Liste von Knoten zerlegt. Daraus entstehen Typst für PDFs und OMML für PowerPoint,
# sodass beide genau denselben Umfang kennen. Knoten sind Tupel aus der Art und ihren Teilen.
Knoten = tuple

# Befehl: Schreibweise in Typst, Zeichen in PowerPoint
_ZEICHEN_JE_ZIEL = {
    "cdot": ("dot.op", "·"), "times": ("times", "×"), "div": ("div", "÷"), "pm": ("plus.minus", "±"), "le": ("<=", "≤"), "leq": ("<=", "≤"),
    "ge": (">=", "≥"), "geq": (">=", "≥"), "ne": ("!=", "≠"), "neq": ("!=", "≠"), "lt": ("<", "<"), "gt": (">", ">"), "approx": ("approx", "≈"),
    "pi": ("pi", "π"), "alpha": ("alpha", "α"), "beta": ("beta", "β"), "gamma": ("gamma", "γ"), "delta": ("delta", "δ"), "Delta": ("Delta", "Δ"),
    "infty": ("infinity", "∞"), "dots": ("dots.h", "…"), "ldots": ("dots.h", "…"), "cdots": ("dots.h.c", "⋯"), "circ": ("compose", "∘"),
    "to": ("arrow.r", "→"), "rightarrow": ("arrow.r", "→"), "Rightarrow": ("arrow.r.double", "⇒"), "degree": ("degree", "°"),
    "sum": ("sum", "∑"), "prod": ("product", "∏"), "int": ("integral", "∫"), "in": ("in", "∈"), "angle": ("angle", "∠"),
    "parallel": ("parallel", "∥"), "perp": ("perp", "⟂"), "quad": ("quad", "\u2003"), "qquad": ("wide", "\u2003\u2003"),
    "backslash": ("backslash", "\\"), "%": ("percent", "%"),
}
# Als Zeichenkette, damit Typst Klammern, Schrägstriche und Ähnliches nicht deutet.
_EINZELN = {"-": "-", "+": "+", "=": "=", "*": "ast.op", "<": "<", ">": ">", "/": "\\/", ":": ":", ",": '","', ";": '";"',
            "(": "paren.l", ")": "paren.r", "[": "bracket.l", "]": "bracket.r", "|": "bar.v", "·": "dot.op", "−": "-", "%": "percent"}
_WEG = {"displaystyle", "textstyle", ",", ";", "!", ":", " ", "limits"}
_TEXT = {"text", "mathrm", "textbf", "operatorname", "mathbf"}


def _zerlege(tex: str) -> list[Knoten]:
    """Kennt den Formelumfang der Sekundarstufe. Unbekanntes löst ValueError aus, statt falsch gesetzt zu werden."""
    teile = re.findall(r"\\[A-Za-z]+|\\.|\d+(?:(?:\{,\}|[.,])\d+)*|\s+|.", tex, re.DOTALL)
    i = 0

    def leer() -> None:
        nonlocal i
        while i < len(teile) and teile[i].isspace():
            i += 1

    def roh_gruppe() -> str:
        nonlocal i
        leer()
        if i >= len(teile) or teile[i] != "{":
            raise ValueError(tex)
        tiefe, start = 0, i + 1
        while i < len(teile):
            tiefe += {"{": 1, "}": -1}.get(teile[i], 0)
            i += 1
            if not tiefe:
                return "".join(teile[start:i - 1])
        raise ValueError(tex)

    def argument() -> list[Knoten]:
        nonlocal i
        leer()
        if i >= len(teile):
            raise ValueError(tex)
        if teile[i] == "{":
            return _zerlege(roh_gruppe())
        # \frac12 meint 1/2: Ohne Klammern zählt nur eine Ziffer.
        if teile[i].isdigit() and len(teile[i]) > 1:
            z, teile[i] = teile[i][0], teile[i][1:]
            return [("zeichen", z, z)]
        k = eines()
        return [k] if k else []

    def grenze() -> str:
        nonlocal i
        leer()
        z = teile[i] if i < len(teile) else ""
        i += 1
        z = {r"\{": "{", r"\}": "}", r"\lbrace": "{", r"\rbrace": "}"}.get(z, z)
        if z == ".":
            return ""
        if z not in ("(", ")", "[", "]", "|", "{", "}"):
            raise ValueError(tex)
        return z

    def eines() -> Knoten | None:
        nonlocal i
        t = teile[i]
        i += 1
        if t.isspace():
            return None
        if t[0].isdigit():
            return ("text", t.replace("{,}", ","))
        if t == "{":
            i -= 1
            return ("gruppe", _zerlege(roh_gruppe()))
        if t in "^_":
            if t == "^":
                leer()
                rest = "".join(teile[i:i + 3])
                if rest.startswith((r"\circ", r"{\circ}")):
                    argument()
                    return ("zeichen", "degree", "°")
            return ("hoch" if t == "^" else "tief", argument())
        if t[0] != "\\":
            if t in "})&#$\"" and t != ")":
                raise ValueError(tex)
            if t.isalpha():
                return ("zeichen", t, t)
            return ("zeichen", _EINZELN[t], {"-": "−", "*": "∗"}.get(t, t)) if t in _EINZELN else ("text", t)
        name = t[1:]
        if name in ("frac", "dfrac", "tfrac"):
            return ("bruch", argument(), argument())
        if name == "sqrt":
            leer()
            grad = None
            if i < len(teile) and teile[i] == "[":
                ende = teile.index("]", i)
                grad = _zerlege("".join(teile[i + 1:ende]))
                i = ende + 1
            return ("wurzel", grad, argument())
        if name in ("overline", "bar"):
            return ("strich", argument())
        if name == "vec":
            return ("pfeil", argument())
        if name in _TEXT:
            return ("text", roh_gruppe())
        if name == "left":
            auf, tiefe, start = grenze(), 1, i
            while i < len(teile):
                tiefe += {r"\left": 1, r"\right": -1}.get(teile[i], 0)
                if not tiefe:
                    innen = teile[start:i]
                    i += 1
                    zu = grenze()
                    return ("klammer", auf, _zerlege("".join(innen)), zu)
                i += 1
            raise ValueError(tex)
        if name in ("{", "}"):
            return ("zeichen", "brace.l" if name == "{" else "brace.r", name)
        if name in ("$", "#", "&", "_"):
            return ("text", name)
        if name in _WEG:
            return None
        if name in _FUNKTIONEN:
            return ("funktion", name)
        if name in _ZEICHEN_JE_ZIEL:
            return ("zeichen", *_ZEICHEN_JE_ZIEL[name])
        raise ValueError(tex)

    aus = []
    while i < len(teile):
        if k := eines():
            aus.append(k)
    return aus


def latex_nach_typst(tex: str) -> str:
    return _typst(_zerlege(tex))


def _typst(knoten: list[Knoten]) -> str:
    def zeichenkette(s: str) -> str:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

    def einer(art: str, *t) -> str:
        match art:
            case "zeichen" | "funktion":
                return t[0]
            case "text":
                return zeichenkette(t[0])
            case "gruppe":
                return _typst(t[0]) or '""'
            case "hoch" | "tief":
                return f"{'^' if art == 'hoch' else '_'}({_typst(t[0])})"
            case "bruch":
                return f"frac({_typst(t[0])}, {_typst(t[1])})"
            case "wurzel":
                return f"sqrt({_typst(t[1])})" if t[0] is None else f"root({_typst(t[0])}, {_typst(t[1])})"
            case "strich":
                return f"overline({_typst(t[0])})"
            case "pfeil":
                return f"arrow({_typst(t[0])})"
            case "klammer":
                return f"lr({zeichenkette(t[0])} {_typst(t[1])} {zeichenkette(t[2])})"
        raise ValueError(art)

    return " ".join(einer(*k) for k in knoten)


def latex_nach_omml(tex: str):
    """Die Formel als Element m:oMath, wie PowerPoint und Word sie als bearbeitbare Formel speichern."""
    wurzel = etree.Element(M + "oMath", nsmap={"m": M[1:-1]})
    _omml_teile(_zerlege(tex), wurzel)
    return wurzel


def _omml_teile(knoten: list[Knoten], ziel) -> None:
    def neu(eltern, name: str, **werte: str):
        return etree.SubElement(eltern, M + name, {M + k: v for k, v in werte.items()})

    def teil(eltern, name: str, inhalt: list[Knoten]) -> None:
        _omml_teile(inhalt, neu(eltern, name))

    def lauf(text: str, aufrecht: bool = False) -> None:
        r = neu(ziel, "r")
        if aufrecht:
            neu(neu(r, "rPr"), "sty", val="p")
        t = neu(r, "t")
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    i = 0
    while i < len(knoten):
        art, *t = knoten[i]
        i += 1
        # Hochzahlen und Indizes gehören in OMML um das Zeichen davor herum.
        stellen = {}
        while art not in ("hoch", "tief") and i < len(knoten) and knoten[i][0] in ("hoch", "tief") and knoten[i][0] not in stellen:
            stellen[knoten[i][0]] = knoten[i][1]
            i += 1
        if art in ("hoch", "tief"):
            stellen, art, t = {art: t[0]}, "gruppe", [[]]
        if stellen:
            e = neu(ziel, "sSubSup" if len(stellen) == 2 else "sSup" if "hoch" in stellen else "sSub")
            teil(e, "e", [(art, *t)])
            if "tief" in stellen:
                teil(e, "sub", stellen["tief"])
            if "hoch" in stellen:
                teil(e, "sup", stellen["hoch"])
            continue
        match art:
            case "zeichen":
                lauf(t[1])
            case "text":
                lauf(t[0], aufrecht=True)
            case "funktion":
                lauf(t[0], aufrecht=True)
            case "gruppe":
                _omml_teile(t[0], ziel)
            case "bruch":
                e = neu(ziel, "f")
                teil(e, "num", t[0])
                teil(e, "den", t[1])
            case "wurzel":
                e = neu(ziel, "rad")
                if t[0] is None:
                    neu(neu(e, "radPr"), "degHide", val="1")
                teil(e, "deg", t[0] or [])
                teil(e, "e", t[1])
            case "strich":
                e = neu(ziel, "bar")
                neu(neu(e, "barPr"), "pos", val="top")
                teil(e, "e", t[0])
            case "pfeil":
                e = neu(ziel, "acc")
                neu(neu(e, "accPr"), "chr", val="\u20d7")
                teil(e, "e", t[0])
            case "klammer":
                e = neu(ziel, "d")
                p = neu(e, "dPr")
                neu(p, "begChr", val=t[0])
                neu(p, "endChr", val=t[2])
                teil(e, "e", t[1])


def latex_nach_text(tex: str) -> str:
    """Die Formel in einer Zeile lesbar, zum Beispiel (x+1)/2. Für Programme, die keine Formeln anzeigen."""
    return re.sub(r" +", " ", _zeile(_zerlege(tex))).strip()


def _zeile(knoten: list[Knoten]) -> str:
    def eng(inhalt: list[Knoten]) -> str:
        s = _zeile(inhalt).strip()
        return s if re.fullmatch(r"[\w,.]*", s) else f"({s})"

    aus = ""
    for art, *t in knoten:
        match art:
            case "zeichen":
                aus += f" {t[1]} " if t[1] in "=<>≤≥≠≈+·×÷±→⇒" else t[1]
            case "text":
                aus += t[0]
            case "funktion":
                aus += f"{t[0]} "
            case "gruppe" | "strich" | "pfeil":
                aus += _zeile(t[0])
            case "hoch":
                hoch = _zeile(t[0]).strip()
                aus += hoch.translate(_HOCHZAHLEN) if hoch.isdecimal() else f"^{eng(t[0])}"
            case "tief":
                aus += f"_{eng(t[0])}"
            case "bruch":
                # 1 1/2 statt 11/2
                aus += (" " if aus[-1:].isdigit() else "") + f"{eng(t[0])}/{eng(t[1])}"
            case "wurzel":
                aus += f"{_zeile(t[0]).translate(_HOCHZAHLEN) if t[0] else ''}√{eng(t[1])}"
            case "klammer":
                aus += f"{t[0]}{_zeile(t[1]).strip()}{t[2]}"
    return aus


_HOCHZAHLEN = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
