"""Arbeitsblätter und Klassenarbeiten als Word-Dateien zum Weiterbearbeiten. Der Inhalt ist derselbe wie in den PDFs,
das Aussehen nur ähnlich. Formeln werden echte Word-Formeln, Zeichnungen Bilder."""

import io
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor
from lxml import etree

from . import satz
from .formeln import latex_nach_omml
from .modelle import Blatt

GRUEN, GRAU, ROT = RGBColor(0x1D, 0x4A, 0x3A), RGBColor(0x5A, 0x5A, 0x5A), RGBColor(0xA3, 0x20, 0x20)


def _sauber(text: str) -> str:
    """Zeichen, die in einer Word-Datei nicht stehen dürfen."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\ufffe\uffff]", "", text)


def _schreibe(absatz, stuecke: list[dict], fett: bool = False) -> None:
    for s in stuecke:
        if s["art"] == "formel":
            # Erst als eigenes lxml-Element, dann in das Dokument übernehmen.
            absatz._p.append(etree.fromstring(etree.tostring(latex_nach_omml(s["latex"]))))
        else:
            lauf = absatz.add_run("________" if s["art"] == "luecke" else _sauber(s["wert"]))
            lauf.bold = fett


def _absatz(d, text: str = "", groesse: float | None = None, fett: bool = False, farbe=None, halten: bool = False):
    p = d.add_paragraph()
    p.paragraph_format.keep_with_next = halten
    if text:
        lauf = p.add_run(_sauber(text))
        lauf.bold = fett
        if groesse:
            lauf.font.size = Pt(groesse)
        if farbe:
            lauf.font.color.rgb = farbe
    return p


def _linien(d, anzahl: int) -> None:
    """Schreiblinien: eine Tabelle, von der nur die waagrechten Striche sichtbar sind. Absatzrahmen würde Word zusammenziehen."""
    if anzahl <= 0:
        return
    t = d.add_table(rows=anzahl, cols=1)
    for reihe in t.rows:
        reihe.height, reihe.height_rule = Mm(9), WD_ROW_HEIGHT_RULE.EXACTLY
    rahmen = etree.SubElement(t._tbl.tblPr, qn("w:tblBorders"))
    for seite in ("top", "left", "bottom", "right", "insideH"):
        art = "single" if seite in ("bottom", "insideH") else "nil"
        etree.SubElement(rahmen, qn(f"w:{seite}"), {qn("w:val"): art, qn("w:sz"): "4", qn("w:color"): "787878"})


def _tabelle(d, zeilen: list[list]) -> None:
    """Eine Tabelle; jede Zelle ist Text oder eine Liste von Stücken."""
    t = d.add_table(rows=len(zeilen), cols=len(zeilen[0]))
    t.style = "Table Grid"
    for reihe, werte in zip(t.rows, zeilen, strict=True):
        for zelle, wert in zip(reihe.cells, werte, strict=True):
            _schreibe(zelle.paragraphs[0], [{"art": "text", "wert": wert}] if isinstance(wert, str) else wert)


def _bp(zahl: int) -> str:
    return f"{zahl} Punkt" if zahl == 1 else f"{zahl} Punkte"


def _neues_dokument():
    d = Document()
    seite = d.sections[0]
    seite.page_width, seite.page_height = Mm(210), Mm(297)
    seite.left_margin = seite.right_margin = Cm(2)
    seite.top_margin = seite.bottom_margin = Cm(2)
    stil = d.styles["Normal"]
    stil.font.name, stil.font.size = "Arial", Pt(12)
    return d


def _blatt(d, daten: dict, blatt: dict, ordner: Path) -> None:
    arbeit, loesungen = daten["arbeit"], daten["loesungen"]
    kopf = [daten["fach"], f"Klasse {daten['klasse']}" if daten["klasse"] else "", f"Niveau {blatt['niveau']}", f"Gruppe {daten['gruppe']}" if daten["gruppe"] else ""]
    _absatz(d, " · ".join(filter(None, kopf)), 9, farbe=GRAU)
    titel = ("Klassenarbeit: " if arbeit else "") + daten["titel"] + (" – Lösungen" if loesungen else "")
    _absatz(d, titel, 17, True, GRUEN, True)
    if not loesungen:
        _absatz(d, "Name: ______________________________     Datum: ______________")
        if arbeit:
            _absatz(d, f"Arbeitszeit: {arbeit['minuten']} Minuten. Hilfsmittel: {arbeit['hilfsmittel']}")
            _absatz(d, f"Punkte: ______ von {blatt['punkte']}" + ("     Note: ______" if arbeit["noten"] else ""))
    elif arbeit and arbeit["noten"]:
        _absatz(d, f"Notenschlüssel ({_bp(blatt['punkte'])})", halten=True)
        _tabelle(d, [["Note", *map(str, range(1, 7))], ["ab Punkten", *blatt["grenzen"], "darunter"]])
    elif arbeit:
        _absatz(d, f"Insgesamt {_bp(blatt['punkte'])}")

    for nr, a in enumerate(blatt["aufgaben"], 1):
        p = _absatz(d, f"Aufgabe {nr}: ", 13, True, halten=True)
        _schreibe(p, a["titel"], fett=True)
        if arbeit:
            lauf = p.add_run(f"   ({_bp(a['punkte'])})" if loesungen else f"   ___ / {_bp(a['punkte'])}")
            lauf.font.size, lauf.font.color.rgb = Pt(10), GRAU
        if not loesungen:
            for stuecke in (a["auftrag"], a["zusatz"]):
                if stuecke:
                    _schreibe(_absatz(d, halten=True), stuecke)
            if a["bild"]:
                _bild(d, (ordner / a["bild"]).read_bytes(), 11, 6)
            if a["figur"]:
                _bild(d, satz.zeichnung_png(a["figur"]), 16, 10, ppi=200)
        mehrere = len(a["items"]) > 1
        for k, item in enumerate(a["items"]):
            p = _absatz(d, f"{chr(97 + k)}) " if mehrere else "", fett=True)
            if loesungen:
                _schreibe(p, item["loesung"])
                if item["geprueft"] is False:
                    lauf = p.add_run("  Bitte prüfen: Ergebnis stimmt nicht.")
                    lauf.font.size, lauf.font.color.rgb = Pt(9), ROT
                if arbeit:
                    p.add_run(f"  ({item['punkte']} P.{': ' if item['bewertung'] else ''}")
                    _schreibe(p, item["bewertung"])
                    p.add_run(")")
            else:
                _schreibe(p, item["frage"])
                if arbeit and mehrere:
                    p.add_run(f"  ({item['punkte']} P.)").font.color.rgb = GRAU
                _linien(d, a["zeilen"])

    if loesungen:
        return
    if daten["woerter"]:
        _absatz(d, "Wörter", 13, True, halten=True)
        _tabelle(d, [[w["wort"], w["erklaerung"]] for w in daten["woerter"]])
    if daten["checkliste"]:
        _absatz(d, "Checkliste", 13, True, halten=True)
        _tabelle(d, [["", "sicher", "noch üben"], *([z, "☐", "☐"] for z in daten["checkliste"])])


def _bild(d, daten: bytes, breite_cm: float, hoehe_cm: float, ppi: int | None = None) -> None:
    """Fügt ein Bild in seiner natürlichen Größe ein, höchstens so groß wie angegeben."""
    from PIL import Image

    breite, hoehe = Image.open(io.BytesIO(daten)).size
    je_cm = (ppi or 150) / 2.54
    faktor = min(1, breite_cm / (breite / je_cm), hoehe_cm / (hoehe / je_cm))
    d.add_picture(io.BytesIO(daten), width=Cm(breite / je_cm * faktor))


def schreibe(b: Blatt, ordner: Path) -> list[tuple[str, bytes]]:
    """(Dateiname, Inhalt) je Niveau und für die Lösungen."""
    vorhanden = {a.bild for a in b.aufgaben if a.bild and (ordner / "bilder" / a.bild).is_file()}
    aus = []
    for name, niveaus, loesungen in [*((n, [n], False) for n in b.niveaus), ("Lösungen", b.niveaus, True)]:
        daten = satz.daten(b, niveaus, loesungen, vorhanden)
        d = _neues_dokument()
        for i, blatt in enumerate(daten["blaetter"]):
            if i:
                d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            _blatt(d, daten, blatt, ordner)
        puffer = io.BytesIO()
        d.save(puffer)
        aus.append((f"{name}.docx", puffer.getvalue()))
    return aus
