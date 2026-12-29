"""Liest Text aus Arbeitsblättern und teilt ihn in Aufgaben. Alles geschieht auf diesem Computer."""

import io
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from . import bilder as bi
from . import ocr
from .formeln import M, omml_nach_latex
from .modelle import Fehler
from .texte import txt

FORMATE = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".md", ".txt"}
# Fotos werden aus Ordnern nur auf Wunsch gelesen, denn darunter sind oft ganz andere Bilder.
FOTOFORMATE = {".jpg", ".jpeg", ".png", ".heic"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


# Steigt, wenn das Lesen mehr findet als früher. Dann werden unveränderte Dateien einmal neu gelesen.
LESER = 1


def lies_text(pfad: Path, bildordner: Path | None = None) -> str:
    """Text der Datei. Mit Bildordner werden die Bilder dort abgelegt und im Text als Marke vermerkt."""
    return lies(pfad, bildordner).text


@dataclass
class Gelesen:
    text: str
    # Zeilen, die durch Texterkennung entstanden sind
    erkannt: frozenset[str] = frozenset()
    hinweise: tuple[str, ...] = ()


def lies(pfad: Path, bildordner: Path | None = None) -> Gelesen:
    ext = pfad.suffix.lower()
    erkannt: list[str] = []
    hinweise: list[str] = []
    if ext == ".pdf":
        text, erkannt, hinweise = _pdf(pfad, bildordner)
    elif ext in FOTOFORMATE:
        text = ocr.lies(pfad.read_bytes())
        erkannt = text.split("\n")
    elif ext == ".docx":
        text = _docx(pfad, bildordner)
    elif ext == ".pptx":
        text = _pptx(pfad, bildordner)
    elif ext in (".doc", ".ppt"):
        text = _altes_format(pfad, bildordner)
    elif ext in (".md", ".txt"):
        text = pfad.read_text("utf-8", errors="replace")
    else:
        raise Fehler(txt("Das Format {endung} kann nicht gelesen werden.", endung=ext or txt("(ohne Endung)")))
    text = saeubere(text)
    if len(re.sub(r"\W", "", bi.ohne_marken(text, ""))) < 10:
        raise Fehler(txt("Kein lesbarer Text gefunden."))
    return Gelesen(text, frozenset(filter(None, saeubere("\n".join(erkannt)).split("\n"))), tuple(hinweise))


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
            erste = next((z for z in bi.ohne_marken(t, "").split("\n") if z.strip()), "Bild")
            aus.append(("Vorspann" if i == 0 and len(bloecke) > 1 else re.sub(r"[#*]", "", erste).strip()[:90], t))
    return aus


# --- PDF ---

def _pdf(pfad: Path, bildordner: Path | None = None) -> tuple[str, list[str], list[str]]:
    import pdfplumber
    from pdfminer.pdfdocument import PDFPasswordIncorrect

    try:
        with pdfplumber.open(pfad) as pdf:
            bilder = _pdf_bilder(pdf.pages, bildordner) if bildordner else {}
            seiten, erkannt, fehlend = [], [], []
            for i, s in enumerate(pdf.pages):
                if not _ist_scan(s):
                    seiten.append(_seite(s, bilder.get(i, [])))
                    continue
                try:
                    seiten.append(_erkenne(s))
                    erkannt += seiten[-1]
                except Fehler as x:
                    fehlend.append((i + 1, x))
            # Seiten mit echtem Text gehen nicht verloren, nur weil eine andere nicht erkannt werden kann.
            if fehlend and not any(seiten):
                raise fehlend[0][1]
    except Fehler:
        raise
    except PDFPasswordIncorrect:
        raise Fehler(txt("Diese PDF ist mit einem Kennwort geschützt.")) from None
    except Exception as e:
        if isinstance(e.__cause__ or (e.args[0] if e.args else None), PDFPasswordIncorrect):
            raise Fehler(txt("Diese PDF ist mit einem Kennwort geschützt.")) from None
        raise Fehler(txt("Diese PDF lässt sich nicht öffnen.")) from e
    hinweise = [txt("Seite {seite} wurde nicht gelesen: {grund}", seite=nr, grund=str(x)) for nr, x in fehlend]
    return "\n".join(_ohne_kopf_und_fuss(seiten)), erkannt, hinweise


def _ist_scan(seite) -> bool:
    """Eine Seite ohne nennenswerten Text, die vor allem aus einem Bild besteht."""
    if len(re.sub(r"\W", "", seite.extract_text() or "")) >= 10:
        return False
    flaeche = sum(max(0, b["x1"] - b["x0"]) * max(0, b["bottom"] - b["top"]) for b in seite.images)
    return flaeche > 0.3 * seite.width * seite.height


def _erkenne(seite) -> list[str]:
    bild = io.BytesIO()
    seite.to_image(resolution=250).original.convert("RGB").save(bild, "PNG")
    return ocr.lies(bild.getvalue()).split("\n")


def _pdf_bilder(seiten, bildordner: Path) -> dict[int, list[tuple[float, float, str]]]:
    """Je Seite (linker Rand, Mitte der Höhe, Name) der Bilder. Seitenfüllende Scans und Bilder auf jeder Seite (Logos) zählen nicht."""
    aus: dict[int, list[tuple[float, float, str]]] = {}
    for i, seite in enumerate(seiten):
        gemalt = None
        for b in seite.images[:30]:
            kasten = (max(b["x0"], seite.bbox[0]), max(b["top"], seite.bbox[1]), min(b["x1"], seite.bbox[2]), min(b["bottom"], seite.bbox[3]))
            breite, hoehe = kasten[2] - kasten[0], kasten[3] - kasten[1]
            if breite < 30 or hoehe < 30 or breite * hoehe > 0.8 * seite.width * seite.height:
                continue
            try:
                # Die Fläche abmalen statt die eingebettete Datei zu lesen: Das geht bei jeder Art von Bild.
                gemalt = gemalt or seite.to_image(resolution=150).original
                f = 150 / 72
                name = bi.merke(gemalt.crop(tuple(round((w - seite.bbox[k % 2]) * f) for k, w in enumerate(kasten))), bildordner)
            except Exception:  # noqa: BLE001, S112 - ein kaputtes Bild darf das Einlesen nicht verhindern
                continue
            if name:
                aus.setdefault(i, []).append((kasten[0], (kasten[1] + kasten[3]) / 2, name))
    if len(seiten) > 1:
        ueberall = set.intersection(*({n for _, _, n in aus.get(i, [])} for i in range(len(seiten))))
        aus = {i: [x for x in liste if x[2] not in ueberall] for i, liste in aus.items()}
    return aus


def _seite(seite, bilder: list[tuple[float, float, str]] = ()) -> list[str]:
    rinne = _spaltenrinne(seite)
    if rinne is None:
        return _mit_marken(seite, list(bilder))
    links = seite.crop((seite.bbox[0], seite.bbox[1], rinne, seite.bbox[3]))
    rechts = seite.crop((rinne, seite.bbox[1], seite.bbox[2], seite.bbox[3]))
    return _mit_marken(links, [b for b in bilder if b[0] < rinne]) + _mit_marken(rechts, [b for b in bilder if b[0] >= rinne])


def _mit_marken(seite, bilder: list[tuple[float, float, str]]) -> list[str]:
    """Die Zeilen der Seite, jede Bildmarke hinter der letzten Zeile, die über der Bildmitte beginnt."""
    zeilen = (seite.extract_text() or "").split("\n")
    if not bilder:
        return zeilen
    oben = [z["top"] for z in seite.extract_text_lines()]
    for _, mitte, name in sorted(bilder, key=lambda b: -b[1]):
        zeilen.insert(min(sum(t < mitte for t in oben), len(zeilen)), bi.marke(name))
    return zeilen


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
    # Bildmarken zählen nicht als Kopf- oder Fußzeile und verschieben sie auch nicht.
    nur_text = [[i for i, z in enumerate(s) if not bi.MARKE.fullmatch(z)] for s in voll]
    rand = Counter(r for s, t in zip(voll, nur_text, strict=True) if t for r in {norm(s[t[0]]), norm(s[t[-1]])})
    aus = []
    for s, t in zip(voll, nur_text, strict=True):
        for i, z in enumerate(s):
            if t and i in (t[0], t[-1]) and ((len(seiten) > 1 and rand[norm(z)] > 1) or re.fullmatch(r"(Seite\s*)?\d+(\s*(/|von)\s*\d+)?", z.strip())):
                continue
            aus.append(z)
    return aus


# --- Word ---

def _absatztext(p, bild: Callable[[str], str] | None = None) -> str:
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
                aus.append("\n" + "\n".join(_absatztext(q, bild) for k in kasten for q in k.iter(W + "p")) + "\n")
            elif any(isinstance(x.tag, str) and etree.QName(x).localname in ("pic", "imagedata") for x in el.iter()):
                marken = [bild(k) for x in el.iter() if isinstance(x.tag, str) and etree.QName(x).localname in ("blip", "imagedata")
                          and (k := x.get(R + "embed") or x.get(R + "id"))] if bild else []
                aus.append("".join(marken) or "[Bild]")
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


def _docx_bild(pfad: Path, bildordner: Path) -> Callable[[str], str]:
    """Aus dem Verweis in Word wird eine Bildmarke."""
    def lies(kennung: str) -> str:
        try:
            with zipfile.ZipFile(pfad) as z:
                ziele = {r.get("Id"): r.get("Target") for r in _xml(z.read("word/_rels/document.xml.rels")) if r.get("TargetMode") != "External"}
                ziel = ziele[kennung]
                info = z.getinfo(ziel.lstrip("/") if ziel.startswith("/") else posixpath.normpath(f"word/{ziel}"))
                if info.file_size > bi.GROESSTE_DATEI:
                    return "[Bild]"
                name = bi.merke(z.read(info), bildordner)
        except (KeyError, zipfile.BadZipFile, etree.XMLSyntaxError):
            return "[Bild]"
        return bi.marke(name) if name else "[Bild]"

    return lies


def _docx(pfad: Path, bildordner: Path | None = None) -> str:
    bild = _docx_bild(pfad, bildordner) if bildordner else None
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
        return nummern.marke(p) + _absatztext(p, bild)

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

def _pptx(pfad: Path, bildordner: Path | None = None) -> str:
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
            elif f.shape_type == MSO_SHAPE_TYPE.PICTURE or (f.is_placeholder and hasattr(f, "image")):
                name = None
                if bildordner:
                    try:
                        name = bi.merke(f.image.blob, bildordner)
                    except (KeyError, ValueError, AttributeError):
                        pass
                zeilen.append(bi.marke(name) if name else "[Bild]")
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


def _altes_format(pfad: Path, bildordner: Path | None = None) -> str:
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
        return _docx(ziel, bildordner) if neu == ".docx" else _pptx(ziel, bildordner)
