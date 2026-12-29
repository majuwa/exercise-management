"""Schreibt einen Foliensatz als PowerPoint-Datei mit echten Titeln, Notizen und bearbeitbaren Formeln."""

import copy
import io

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Cm

from .folien import ABSTAND, ANWEISUNG, BREITE, HOEHE, INNEN, OBEN, RAND, SCHRIFT, SCHRIFT_KLEIN, Seite, seiten, spaltenbreite
from .formeln import M, latex_nach_omml, latex_nach_text
from .modelle import Foliensatz
from .satz import zerlege_text

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
A14 = "{http://schemas.microsoft.com/office/drawing/2010/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
FARBE, GRAU, HELL = "1D4A3A", "5F6B66", "E8F0EC"


def schreibe(s: Foliensatz) -> bytes:
    p = _vorlage()
    for nr, seite in enumerate(seiten(s)):
        _titelseite(p, seite) if nr == 0 else _seite(p, seite)
    p.core_properties.title, p.core_properties.author = s.titel, ""
    aus = io.BytesIO()
    p.save(aus)
    return aus.getvalue()


def _vorlage():
    """Die leere Vorlage von python-pptx in 16:9 und mit unseren Farben. Alles steht im Master, damit PowerPoint-Designs weiter wirken."""
    p = Presentation()
    faktor = Cm(BREITE) / p.slide_width
    p.slide_width, p.slide_height = Cm(BREITE), Cm(HOEHE)
    master = p.slide_master
    for ebene in (master, *master.slide_layouts):
        for xfrm in ebene._element.iter(A + "xfrm"):
            for teil, name in (("off", "x"), ("ext", "cx")):
                k = xfrm.find(A + teil)
                k.set(name, str(round(int(k.get(name)) * faktor)))
    for f in master.placeholders:
        if f.placeholder_format.type.name == "TITLE":
            _lege(f, RAND, 1.2, BREITE - 2 * RAND, 2.4)
        elif f.placeholder_format.type.name == "BODY":
            _lege(f, RAND, OBEN, BREITE - 2 * RAND, INNEN)
    stile = master._element.find(qn("p:txStyles"))
    titel = stile.find(f"{qn('p:titleStyle')}/{A}lvl1pPr")
    titel.set("algn", "l")
    _schrift(titel.find(A + "defRPr"), 36, FARBE, fett=True)
    text = stile.find(f"{qn('p:bodyStyle')}/{A}lvl1pPr")
    _schrift(text.find(A + "defRPr"), SCHRIFT)
    for rel in master.part.rels.values():
        if rel.reltype.endswith("/theme"):
            thema = etree.fromstring(rel.target_part.blob)
            for art in ("majorFont", "minorFont"):
                thema.find(f".//{A}{art}/{A}latin").set("typeface", "Arial")
            akzent = thema.find(f".//{A}accent1")
            akzent[:] = [etree.Element(A + "srgbClr", val=FARBE)]
            rel.target_part._blob = etree.tostring(thema, xml_declaration=True, encoding="UTF-8", standalone=True)
    titelfolie = p.slide_layouts[0]
    for f in titelfolie.placeholders:
        if f.placeholder_format.idx == 0:
            _lege(f, RAND, 5.4, BREITE - 2 * RAND, 4)
            f.text_frame._txBody.find(A + "lstStyle").append(_ebene(48, FARBE, fett=True))
            f.text_frame._txBody.bodyPr.set("anchor", "b")
        elif f.placeholder_format.idx == 1:
            _lege(f, RAND, 9.9, BREITE - 2 * RAND, 3)
            stil = f.text_frame._txBody.find(A + "lstStyle")
            stil[:] = [_ebene(24, GRAU)]
    return p


def _lege(form, x: float, y: float, breite: float, hoehe: float) -> None:
    form.left, form.top, form.width, form.height = Cm(x), Cm(y), Cm(breite), Cm(hoehe)


def _schrift(rpr, groesse: int, farbe: str | None = None, fett: bool = False) -> None:
    rpr.set("sz", str(groesse * 100))
    if fett:
        rpr.set("b", "1")
    if farbe:
        if (alt := rpr.find(A + "solidFill")) is not None:
            rpr.remove(alt)
        fuellung = etree.Element(A + "solidFill")
        etree.SubElement(fuellung, A + "srgbClr", val=farbe)
        rpr.insert(0, fuellung)


def _ebene(groesse: int, farbe: str | None = None, fett: bool = False):
    e = etree.Element(A + "lvl1pPr", marL="0", indent="0", algn="l")
    etree.SubElement(e, A + "buNone")
    _schrift(etree.SubElement(e, A + "defRPr"), groesse, farbe, fett)
    return e


def klartext(text: str) -> str:
    """Text mit lesbaren Formeln, zum Beispiel 1/2. Titel brauchen ihn, damit PowerPoint sie in der Gliederung zeigt."""
    return "".join(latex_nach_text(t["latex"]) if t["art"] == "formel" else t["wert"] for t in zerlege_text(text))


def _titelseite(p, seite: Seite) -> None:
    f = p.slides.add_slide(p.slide_layouts[0])
    f.shapes.title.text = klartext(seite.titel)
    f.placeholders[1].text = seite.untertitel


def _seite(p, seite: Seite) -> None:
    f = p.slides.add_slide(p.slide_layouts[5 if seite.spalten else 1])
    f.shapes.title.text = klartext(seite.titel)
    if seite.notiz:
        f.notes_slide.notes_text_frame.text = seite.notiz
    if not seite.spalten:
        _fuelle(f.placeholders[1], seite.zeilen)
        return
    oben, hoehe = OBEN, INNEN
    if seite.zeilen:
        _fuelle(_textfeld(f, RAND, OBEN - 0.2, BREITE - 2 * RAND, ANWEISUNG), seite.zeilen)
        oben, hoehe = OBEN + ANWEISUNG, INNEN - ANWEISUNG
    b = spaltenbreite(len(seite.spalten))
    for i, s in enumerate(seite.spalten):
        if not s.zeilen:
            continue
        feld = _textfeld(f, RAND + i * (b + ABSTAND), oben, b, hoehe)
        feld.name = f"Niveau {s.niveau}"
        feld.fill.solid()
        feld.fill.fore_color.rgb = RGBColor.from_string(HELL)
        rahmen = feld.text_frame
        rahmen.margin_left = rahmen.margin_right = rahmen.margin_top = Cm(0.6)
        kopf = rahmen.paragraphs[0].add_run()
        kopf.text = f"Niveau {s.niveau}"
        kopf.font.bold = True
        kopf.font.color.rgb = RGBColor.from_string(FARBE)
        _fuelle(feld, s.zeilen, anhaengen=True)


def _textfeld(folie, x: float, y: float, breite: float, hoehe: float):
    feld = folie.shapes.add_textbox(Cm(x), Cm(y), Cm(breite), Cm(hoehe))
    feld.text_frame.word_wrap = True
    feld.text_frame.auto_size = MSO_AUTO_SIZE.NONE
    # Die Größe steht in der Form und nicht an jedem Wort, damit Text und Formeln sich gemeinsam ändern lassen.
    feld.text_frame._txBody.find(A + "lstStyle").append(_ebene(SCHRIFT_KLEIN))
    return feld


def _fuelle(form, zeilen: list[str], anhaengen: bool = False) -> None:
    rahmen = form.text_frame
    for i, zeile in enumerate(zeilen):
        absatz = rahmen.paragraphs[0] if i == 0 and not anhaengen else rahmen.add_paragraph()
        absatz.space_before = Cm(0.35) if i or anhaengen else 0
        for t in zerlege_text(zeile):
            if t["art"] == "formel":
                absatz._p.append(_formel(t["latex"]))
            else:
                # Zeilenumbrüche werden zu eigenen Elementen.
                for k, stueck in enumerate(t["wert"].split("\n")):
                    if k:
                        absatz.add_line_break()
                    if stueck:
                        absatz.add_run().text = stueck
    if form._element.find(f".//{A14}m") is not None:
        _huelle(form._element)


def _formel(tex: str):
    e = etree.Element(A14 + "m", nsmap={"a14": A14[1:-1], "m": M[1:-1]})
    formel = latex_nach_omml(tex)
    e.append(formel)
    e.set("ersatz", latex_nach_text(tex))
    schrift = etree.Element(A + "rPr", lang="de-DE", nsmap={"a": A[1:-1]})
    etree.SubElement(schrift, A + "latin", typeface="Cambria Math")
    for r in formel.iter(M + "r"):
        r.find(M + "t").addprevious(copy.deepcopy(schrift))
    return e


def _huelle(form) -> None:
    """Wie in Dateien aus PowerPoint: eine Fassung mit Formeln und eine nur mit Text für Programme, die keine Formeln können."""
    ersatz = copy.deepcopy(form)
    for m in list(ersatz.iter(A14 + "m")):
        r = etree.Element(A + "r")
        etree.SubElement(r, A + "rPr", lang="de-DE")
        etree.SubElement(r, A + "t").text = m.get("ersatz")
        m.getparent().replace(m, r)
    for m in form.iter(A14 + "m"):
        del m.attrib["ersatz"]
    huelle = etree.Element(MC + "AlternateContent", nsmap={"mc": MC[1:-1]})
    wahl = etree.SubElement(huelle, MC + "Choice", nsmap={"a14": A14[1:-1]}, Requires="a14")
    form.getparent().replace(form, huelle)
    wahl.append(form)
    etree.SubElement(huelle, MC + "Fallback").append(ersatz)
