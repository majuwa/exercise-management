"""Liest Text aus Arbeitsblättern und teilt ihn in Aufgaben. Alles geschieht auf diesem Computer."""

import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from lxml import etree

from .formeln import M, omml_nach_latex
from .modelle import Fehler
from .texte import txt

FORMATE = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".md", ".txt"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"


def lies_text(pfad: Path) -> str:
    ext = pfad.suffix.lower()
    if ext == ".pdf":
        text = _pdf(pfad)
    elif ext == ".docx":
        text = _docx(pfad)
    elif ext == ".pptx":
        text = _pptx(pfad)
    elif ext in (".doc", ".ppt"):
        text = _altes_format(pfad)
    elif ext in (".md", ".txt"):
        text = pfad.read_text("utf-8", errors="replace")
    else:
        raise Fehler(txt("Das Format {endung} kann nicht gelesen werden.", endung=ext or txt("(ohne Endung)")))
    text = saeubere(text)
    if len(re.sub(r"\W", "", text)) < 10:
        raise Fehler(txt("Kein lesbarer Text gefunden.") + (txt(" Wahrscheinlich ist es ein Scan; Scans werden noch nicht unterstützt.") if ext == ".pdf" else ""))
    return text


def saeubere(text: str) -> str:
    text = re.sub(r"[ \t\u00a0]+", " ", text.replace("\u00ad", ""))
    text = re.sub(r"_{4,}|\.{5,}|…{2,}", "___", text)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(z.strip() for z in text.split("\n"))).strip()


# --- Aufgaben trennen ---

_MIT_WORT = re.compile(r"^(?:#+\s*)?(?:\*\*)?(?:Aufgabe|Übung|Nr\.|Station)\s*\d+", re.IGNORECASE)
_MIT_NUMMER = re.compile(r"^(?:#+\s*)?(?:\*\*)?\d{1,2}\s*[.)]\s+\S")


def teile(text: str) -> list[tuple[str, str]]:
    """Aufgaben als (Titel, Text). Ein Text vor der ersten Aufgabe wird zum Vorspann."""
    zeilen = text.split("\n")
    muster = next((m for m in (_MIT_WORT, _MIT_NUMMER) if sum(bool(m.match(z)) for z in zeilen) >= 2), None)
    if muster is None and any(_MIT_WORT.match(z) for z in zeilen):
        muster = _MIT_WORT
    bloecke: list[list[str]] = [[]]
    for z in zeilen:
        if muster and muster.match(z):
            bloecke.append([])
        bloecke[-1].append(z)
    aus = []
    for i, b in enumerate(bloecke):
        t = "\n".join(b).strip()
        if t:
            aus.append(("Vorspann" if i == 0 and len(bloecke) > 1 else re.sub(r"[#*]", "", t.split("\n")[0]).strip()[:90], t))
    return aus


# --- PDF ---

def _pdf(pfad: Path) -> str:
    import pdfplumber
    from pdfminer.pdfdocument import PDFPasswordIncorrect

    try:
        with pdfplumber.open(pfad) as pdf:
            seiten = [_seite(s) for s in pdf.pages]
    except PDFPasswordIncorrect:
        raise Fehler(txt("Diese PDF ist mit einem Kennwort geschützt.")) from None
    except Exception as e:
        if isinstance(e.__cause__ or (e.args[0] if e.args else None), PDFPasswordIncorrect):
            raise Fehler(txt("Diese PDF ist mit einem Kennwort geschützt.")) from None
        raise Fehler(txt("Diese PDF lässt sich nicht öffnen.")) from e
    return "\n".join(_ohne_kopf_und_fuss(seiten))


def _seite(seite) -> list[str]:
    rinne = _spaltenrinne(seite)
    if rinne is None:
        return (seite.extract_text() or "").split("\n")
    links = seite.crop((seite.bbox[0], seite.bbox[1], rinne, seite.bbox[3]))
    rechts = seite.crop((rinne, seite.bbox[1], seite.bbox[2], seite.bbox[3]))
    return "\n".join([links.extract_text() or "", rechts.extract_text() or ""]).split("\n")


def _spaltenrinne(seite) -> float | None:
    """Findet den Abstand zwischen zwei Textspalten. Nebeneinander stehende Teilaufgaben gelten nicht als
    Spalten; deshalb müssen in beiden Hälften eigene Aufgaben beginnen."""
    worte = seite.extract_words()
    x0, breite = seite.bbox[0], seite.width
    for proz in (50, 48, 52, 46, 54, 44, 56):
        x = x0 + breite * proz / 100
        if any(w["x0"] < x + 5 and w["x1"] > x - 5 for w in worte):
            continue
        if all(sum(bool(_MIT_WORT.match(z) or _MIT_NUMMER.match(z)) for z in (seite.crop(k).extract_text() or "").split("\n")) >= 1
               for k in ((x0, seite.bbox[1], x, seite.bbox[3]), (x, seite.bbox[1], seite.bbox[2], seite.bbox[3]))):
            return x
        return None
    return None


def _ohne_kopf_und_fuss(seiten: list[list[str]]) -> list[str]:
    def norm(z: str) -> str:
        return re.sub(r"\d+", "#", z.strip())

    voll = [[z for z in s if z.strip()] for s in seiten]
    rand = Counter(r for s in voll if s for r in {norm(s[0]), norm(s[-1])})
    aus = []
    for s in voll:
        for i, z in enumerate(s):
            if i in (0, len(s) - 1) and ((len(seiten) > 1 and rand[norm(z)] > 1) or re.fullmatch(r"(Seite\s*)?\d+(\s*(/|von)\s*\d+)?", z.strip())):
                continue
            aus.append(z)
    return aus


# --- Word ---

def _absatztext(p) -> str:
    """Text eines Absatzes aus Word oder PowerPoint, mit Formeln und Platzhaltern für Bilder."""
    aus: list[str] = []

    def geh(el) -> None:
        if not isinstance(el.tag, str):
            return
        t = el.tag
        if t == M + "oMath":
            f = omml_nach_latex(el)
            aus.append(f"${f}$" if f else "")
        elif t in (W + "t", A + "t"):
            aus.append(el.text or "")
        elif t in (W + "tab", A + "tab"):
            aus.append("\t")
        elif t in (W + "br", W + "cr", A + "br"):
            aus.append("\n")
        elif t == W + "noBreakHyphen":
            aus.append("-")
        elif t in (W + "del", W + "moveFrom", W + "pPr", W + "rPr"):
            return
        elif t == W + "object":
            aus.append("[Objekt nicht lesbar]")
        elif t in (W + "drawing", W + "pict"):
            kasten = list(el.iter(W + "txbxContent"))
            if kasten:
                aus.append("\n" + "\n".join(_absatztext(q) for k in kasten for q in k.iter(W + "p")) + "\n")
            elif any(isinstance(x.tag, str) and etree.QName(x).localname in ("pic", "imagedata") for x in el.iter()):
                aus.append("[Bild]")
        elif t == MC + "AlternateContent":
            wahl = el.find(MC + "Choice")
            geh_alle(wahl if wahl is not None else el)
        else:
            geh_alle(el)

    def geh_alle(el) -> None:
        for k in el:
            geh(k)

    geh_alle(p)
    return "".join(aus)


def _xml(daten: bytes):
    return etree.fromstring(daten, etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False))


def _docx(pfad: Path) -> str:
    try:
        with zipfile.ZipFile(pfad) as z:
            namen = set(z.namelist())
            dok = _xml(z.read("word/document.xml"))
            nummern = _Nummern(_xml(z.read("word/numbering.xml")) if "word/numbering.xml" in namen else None,
                               _xml(z.read("word/styles.xml")) if "word/styles.xml" in namen else None)
    except (zipfile.BadZipFile, KeyError, etree.XMLSyntaxError) as e:
        raise Fehler(txt("Diese Word-Datei lässt sich nicht öffnen. Vielleicht ist sie beschädigt oder mit einem Kennwort geschützt.")) from e

    zeilen: list[str] = []

    def absatz(p) -> str:
        return nummern.marke(p) + _absatztext(p)

    def block(el) -> None:
        for k in el:
            if k.tag == W + "p":
                zeilen.append(absatz(k))
            elif k.tag == W + "tbl":
                for tr in k.iter(W + "tr"):
                    if next(tr.iterancestors(W + "tbl")) is not k:
                        continue
                    zellen = tr.findall(W + "tc")
                    # Zellen mit mehreren Absätzen sind meist Seitenlayout und bleiben untereinander.
                    if len(zellen) > 1 and all(len(list(c.iter(W + "p"))) == 1 for c in zellen):
                        zeilen.append(" | ".join(absatz(next(c.iter(W + "p"))) for c in zellen))
                    else:
                        for c in zellen:
                            block(c)
            elif k.tag in (W + "sdt", W + "sdtContent", W + "ins", W + "customXml"):
                block(k)

    block(dok.find(W + "body"))
    return "\n".join(zeilen)


class _Nummern:
    """Automatische Nummern stehen in Word nicht im Text und müssen mitgezählt werden."""

    def __init__(self, num, stile):
        self.abstrakt, self.listen, self.stil = {}, {}, {}
        self.stand: dict[str, dict[int, int]] = {}
        self.begonnen: set[tuple[str, int]] = set()

        def wert(el, name, sonst=None):
            k = el.find(W + name)
            return sonst if k is None else k.get(W + "val", sonst)

        for a in ([] if num is None else num.findall(W + "abstractNum")):
            self.abstrakt[a.get(W + "abstractNumId")] = {
                int(e.get(W + "ilvl")): (int(wert(e, "start", "1")), wert(e, "numFmt", "decimal"), wert(e, "lvlText", "")) for e in a.findall(W + "lvl")
            }
        for n in ([] if num is None else num.findall(W + "num")):
            neustart = {int(o.get(W + "ilvl")): int(wert(o, "startOverride")) for o in n.findall(W + "lvlOverride") if wert(o, "startOverride")}
            self.listen[n.get(W + "numId")] = (wert(n, "abstractNumId"), neustart)
        for s in ([] if stile is None else stile.findall(W + "style")):
            p = s.find(f"{W}pPr/{W}numPr")
            self.stil[s.get(W + "styleId")] = (None if p is None else wert(p, "numId"), None if p is None else wert(p, "ilvl"), wert(s, "basedOn"))

    def marke(self, p) -> str:
        eig = p.find(W + "pPr")
        if eig is None:
            return ""

        def wert(pfad: str) -> str | None:
            k = eig.find("/".join(W + t for t in pfad.split("/")))
            return None if k is None else k.get(W + "val")

        liste, ebene, stil = wert("numPr/numId"), wert("numPr/ilvl"), wert("pStyle")
        for _ in range(20):
            if stil not in self.stil:
                break
            s_liste, s_ebene, stil = self.stil[stil]
            liste, ebene = liste or s_liste, ebene or s_ebene
        if liste not in self.listen:
            return ""
        abstrakt, neustart = self.listen[liste]
        ebenen, e = self.abstrakt.get(abstrakt, {}), int(ebene or 0)
        if e not in ebenen:
            return ""
        start, format_, text = ebenen[e]
        stand = self.stand.setdefault(abstrakt, {})
        if e in neustart and (liste, e) not in self.begonnen:
            stand[e] = neustart[e]
        else:
            stand[e] = stand[e] + 1 if e in stand else start
        self.begonnen.add((liste, e))
        for tiefer in [k for k in stand if k > e]:
            del stand[tiefer]
        if format_ == "bullet":
            return "- "
        if format_ == "none":
            return ""

        def zahl(m: re.Match) -> str:
            n = int(m[1]) - 1
            s, f, _ = ebenen.get(n, (1, "decimal", ""))
            return _nummer(stand.get(n, s), f)

        marke = re.sub(r"%(\d)", zahl, text)
        return marke + " " if marke else ""


def _nummer(n: int, format_: str) -> str:
    if not 1 <= n < 400:
        return str(n)
    if format_.endswith("Letter"):
        s = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
    elif format_.endswith("Roman"):
        s = ""
        for w, z in ((100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
            s, n = s + z * (n // w), n % w
    else:
        return str(n)
    return s.upper() if format_.startswith("upper") else s


# --- PowerPoint ---

def _pptx(pfad: Path) -> str:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER

    try:
        folien = Presentation(str(pfad)).slides
    except Exception as e:
        raise Fehler(txt("Diese PowerPoint-Datei lässt sich nicht öffnen. Vielleicht ist sie beschädigt oder mit einem Kennwort geschützt.")) from e

    def formen(gruppe):
        # Von oben nach unten lesen; Formen auf fast gleicher Höhe von links nach rechts.
        for f in sorted(gruppe, key=lambda f: (round((f.top or 0) / 360_000), f.left or 0)):
            if f.shape_type == MSO_SHAPE_TYPE.GROUP:
                yield from formen(f.shapes)
            else:
                yield f

    seiten = []
    for folie in folien:
        _hole_formelfelder(folie.shapes._spTree)
        zeilen: list[str] = []
        titel = folie.shapes.title
        if titel is not None:
            zeilen.append(titel.text_frame.text)
        for f in formen(folie.shapes):
            if titel is not None and f.shape_id == titel.shape_id:
                continue
            if f.is_placeholder and f.placeholder_format.type in (PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.DATE):
                continue
            if f.has_text_frame:
                zeilen += _nummeriert(f.text_frame)
            elif getattr(f, "has_table", False) and f.has_table:
                zeilen += [" | ".join(" ".join(_absatztext(p._p) for p in c.text_frame.paragraphs) for c in r.cells) for r in f.table.rows]
            elif f.shape_type == MSO_SHAPE_TYPE.PICTURE:
                zeilen.append("[Bild]")
        seiten.append("\n".join(zeilen))
    return "\n\n".join(seiten)


def _hole_formelfelder(baum) -> None:
    """Textfelder und Tabellen mit Formeln stecken in einer Hülle, die python-pptx übergeht. Ersetzt sie nur im Speicher durch ihren Inhalt."""
    for huelle in [h for h in baum.iter(MC + "AlternateContent") if h.getparent().tag in (P + "spTree", P + "grpSp")]:
        wahl = huelle.find(MC + "Choice")
        for form in wahl if wahl is not None else ():
            if form.tag in (P + "sp", P + "grpSp", P + "graphicFrame"):
                huelle.addprevious(form)


def _nummeriert(rahmen) -> list[str]:
    aus, stand = [], {}
    for p in rahmen.paragraphs:
        text = _absatztext(p._p)
        auto = p._p.find(f"{A}pPr/{A}buAutoNum")
        if auto is not None and text.strip():
            art = auto.get("type", "arabicPeriod")
            stand = {k: v for k, v in stand.items() if k <= p.level}
            stand[p.level] = stand.get(p.level, int(auto.get("startAt", 1)) - 1) + 1
            f = ("lowerLetter" if art.startswith("alphaLc") else "upperLetter" if art.startswith("alphaUc") else
                 "lowerRoman" if art.startswith("romanLc") else "upperRoman" if art.startswith("romanUc") else "decimal")
            text = f"{_nummer(stand[p.level], f)}{')' if 'Paren' in art else '.'} {text}"
        aus.append(text)
    return aus


# --- Alte Formate ---

def libreoffice() -> str | None:
    mac = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    return shutil.which("soffice") or (str(mac) if mac.exists() else None)


def _altes_format(pfad: Path) -> str:
    """.doc und .ppt werden vorher umgewandelt: mit LibreOffice oder, bei .doc auf dem Mac, mit textutil."""
    neu = pfad.suffix.lower() + "x"
    with tempfile.TemporaryDirectory(prefix="uebungsblatt-") as ordner:
        ziel = Path(ordner) / f"datei{neu}"
        if programm := libreoffice():
            quelle = Path(ordner) / f"datei{pfad.suffix.lower()}"
            shutil.copyfile(pfad, quelle)
            befehl = [programm, f"-env:UserInstallation={(Path(ordner) / 'profil').as_uri()}", "--headless", "--convert-to", neu[1:], "--outdir", ordner, str(quelle)]
        elif neu == ".docx" and sys.platform == "darwin":
            befehl = ["/usr/bin/textutil", "-convert", "docx", "-output", str(ziel), str(pfad.resolve())]
        else:
            raise Fehler(txt("Für alte {endung}-Dateien muss LibreOffice installiert sein (kostenlos, libreoffice.org). Oder speichere die Datei als {neu}.", endung=pfad.suffix.lower(), neu=neu))
        try:
            subprocess.run(befehl, check=True, capture_output=True, timeout=120)
        except (subprocess.SubprocessError, OSError) as e:
            raise Fehler(txt("Diese alte Datei ließ sich nicht umwandeln. Speichere sie als {neu}.", neu=neu)) from e
        if not ziel.exists():
            raise Fehler(txt("Diese alte Datei ließ sich nicht umwandeln. Speichere sie als {neu}.", neu=neu))
        return _docx(ziel) if neu == ".docx" else _pptx(ziel)
