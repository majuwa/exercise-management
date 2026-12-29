"""Formeln umwandeln: Word/PowerPoint (OMML) nach LaTeX beim Einlesen, LaTeX nach Typst beim Setzen."""

import re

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


_TYPST = {
    "cdot": "dot.op", "times": "times", "div": "div", "pm": "plus.minus", "le": "<=", "leq": "<=", "ge": ">=", "geq": ">=",
    "ne": "!=", "neq": "!=", "lt": "<", "gt": ">", "approx": "approx", "pi": "pi", "alpha": "alpha", "beta": "beta",
    "gamma": "gamma", "delta": "delta", "Delta": "Delta", "infty": "infinity", "dots": "dots.h", "ldots": "dots.h", "cdots": "dots.h.c",
    "circ": "compose", "to": "arrow.r", "rightarrow": "arrow.r", "Rightarrow": "arrow.r.double", "degree": "degree",
    "sin": "sin", "cos": "cos", "tan": "tan", "log": "log", "ln": "ln", "lg": "lg", "exp": "exp", "min": "min", "max": "max", "lim": "lim",
    "sum": "sum", "prod": "product", "int": "integral", "in": "in", "angle": "angle", "parallel": "parallel", "perp": "perp",
    "quad": "quad", "qquad": "wide", "backslash": "backslash", "%": "percent",
}
_WEG = {"displaystyle", "textstyle", ",", ";", "!", ":", " ", "limits"}
_TEXT = {"text", "mathrm", "textbf", "operatorname", "mathbf"}


def latex_nach_typst(tex: str) -> str:
    """Wandelt den Formelumfang der Sekundarstufe um. Unbekanntes löst ValueError aus, statt falsch gesetzt zu werden."""
    teile = re.findall(r"\\[A-Za-z]+|\\.|\d+(?:(?:\{,\}|[.,])\d+)*|\s+|.", tex, re.DOTALL)
    i = 0

    def zeichenkette(s: str) -> str:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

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

    def argument() -> str:
        nonlocal i
        leer()
        if i >= len(teile):
            raise ValueError(tex)
        if teile[i] == "{":
            return latex_nach_typst(roh_gruppe())
        # \frac12 meint 1/2: Ohne Klammern zählt nur eine Ziffer.
        if teile[i].isdigit() and len(teile[i]) > 1:
            z, teile[i] = teile[i][0], teile[i][1:]
            return z
        return eines()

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

    def eines() -> str:
        nonlocal i
        t = teile[i]
        i += 1
        if t.isspace():
            return ""
        if t[0].isdigit():
            return zeichenkette(t.replace("{,}", ","))
        if t == "{":
            i -= 1
            innen = latex_nach_typst(roh_gruppe())
            return innen or '""'
        if t in "^_":
            if t == "^":
                leer()
                rest = "".join(teile[i:i + 3])
                if rest.startswith((r"\circ", r"{\circ}")):
                    argument()
                    return "degree"
            return f"{t}({argument()})"
        if t[0] != "\\":
            if t in "})&#$\"" and t != ")":
                raise ValueError(tex)
            if t.isalpha():
                return t
            # Als Zeichenkette, damit Typst Klammern, Schrägstriche und Ähnliches nicht deutet.
            return {"-": "-", "+": "+", "=": "=", "*": "ast.op", "<": "<", ">": ">", "/": "\\/", ":": ":", ",": '","', ";": '";"',
                    "(": "paren.l", ")": "paren.r", "[": "bracket.l", "]": "bracket.r", "|": "bar.v", "·": "dot.op", "−": "-", "%": "percent",
                    }.get(t, zeichenkette(t))
        name = t[1:]
        if name in ("frac", "dfrac", "tfrac"):
            return f"frac({argument()}, {argument()})"
        if name == "sqrt":
            leer()
            if i < len(teile) and teile[i] == "[":
                ende = teile.index("]", i)
                grad = latex_nach_typst("".join(teile[i + 1:ende]))
                i = ende + 1
                return f"root({grad}, {argument()})"
            return f"sqrt({argument()})"
        if name in ("overline", "bar"):
            return f"overline({argument()})"
        if name == "vec":
            return f"arrow({argument()})"
        if name in _TEXT:
            return zeichenkette(roh_gruppe())
        if name == "left":
            auf, innen, tiefe, start = grenze(), [], 1, i
            while i < len(teile):
                tiefe += {r"\left": 1, r"\right": -1}.get(teile[i], 0)
                if not tiefe:
                    innen = teile[start:i]
                    i += 1
                    zu = grenze()
                    arg = f"{zeichenkette(auf)} {latex_nach_typst(''.join(innen))} {zeichenkette(zu)}"
                    return f"lr({arg})"
                i += 1
            raise ValueError(tex)
        if name in ("{", "}"):
            return "brace.l" if name == "{" else "brace.r"
        if name in ("$", "#", "&", "_"):
            return zeichenkette(name)
        if name in _WEG:
            return ""
        if name in _TYPST:
            return _TYPST[name]
        raise ValueError(tex)

    aus = []
    while i < len(teile):
        s = eines()
        if s:
            aus.append(s)
    return " ".join(aus)
