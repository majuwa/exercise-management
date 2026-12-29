import shutil
import subprocess
import sys
import zipfile

import pytest
from conftest import FIXTURES
from pptx import Presentation
from pptx.util import Cm

from uebungsblatt.einlesen import libreoffice, lies_text, teile
from uebungsblatt.modelle import Fehler
from uebungsblatt.satz import _stuecke

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def test_pdf_ohne_kopf_und_fuss():
    t = teile(lies_text(FIXTURES / "acht-aufgaben.pdf"))
    assert len(t) == 8
    assert t[3] == ("Aufgabe 4: Übungsteil", "Aufgabe 4: Übungsteil\nSetze ein: ___ + 5 = 12")


def test_scan():
    with pytest.raises(Fehler, match="Kein lesbarer Text"):
        lies_text(FIXTURES / "scan.pdf")


def test_word():
    assert [t for t, _ in teile(lies_text(FIXTURES / "brueche.docx"))] == ["Vorspann", "1. Rechne aus: 3 + 4 =", "2. Runde 347 auf Zehner.", "3. Vergleiche 1/2 und 3/8."]


def test_word_nummern_formeln_bilder_tabellen(tmp_path):
    def m(t):
        return f"<m:r><m:t>{t}</m:t></m:r>"

    def bruch(z, n):
        return f"<m:f><m:num>{m(z)}</m:num><m:den>{m(n)}</m:den></m:f>"

    def t(s):
        return f'<w:r><w:t xml:space="preserve">{s}</w:t></w:r>'

    def p(inhalt, nr="", ebene=0):
        num = f'<w:pPr><w:numPr><w:ilvl w:val="{ebene}"/><w:numId w:val="{nr}"/></w:numPr></w:pPr>' if nr else ""
        return f"<w:p>{num}{inhalt}</w:p>"

    def lvl(i, f, x):
        return f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{f}"/><w:lvlText w:val="{x}"/></w:lvl>'

    körper = "".join([
        p(t("Brüche &amp; Co")), p(t("Berechne."), "1"),
        p(f"<m:oMath>{bruch('1', '2')}{m('+')}{bruch('2,5', '4')}{m('=')}</m:oMath>", "1", 1),
        p(f"<m:oMathPara><m:oMath><m:sSup><m:e>{m('x')}</m:e><m:sup>{m('2')}</m:sup></m:sSup>{m('·3')}</m:oMath></m:oMathPara>", "1", 1),
        p(t("Zwischentext")), p(f"{t('Wie groß ist ')}<w:r><w:drawing><pic:pic/></w:drawing></w:r>{t(' die Fläche?')}", "1"),
        p(t("Neue Zählung"), "2"),
        f"<w:tbl><w:tr><w:tc>{p(t('x'))}</w:tc><w:tc>{p(t('3'))}</w:tc></w:tr><w:tr><w:tc>{p(t('links')) + p(t('unten'))}</w:tc><w:tc>{p(t('rechts'))}</w:tc></w:tr></w:tbl>",
    ])
    datei = tmp_path / "a.docx"
    with zipfile.ZipFile(datei, "w") as z:
        z.writestr("word/document.xml", f'<w:document {W} xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:pic="urn:pic"><w:body>{körper}</w:body></w:document>')
        z.writestr("word/numbering.xml", f'<w:numbering {W}><w:abstractNum w:abstractNumId="0">{lvl(0, "decimal", "%1.")}{lvl(1, "lowerLetter", "%2)")}</w:abstractNum>'
                   '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="0"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num></w:numbering>')
    assert lies_text(datei).split("\n") == [
        "Brüche & Co", "1. Berechne.", r"a) $\frac{1}{2}+\frac{2{,}5}{4}=$", r"b) ${x}^{2}\cdot 3$", "Zwischentext",
        "2. Wie groß ist [Bild] die Fläche?", "1. Neue Zählung", "x | 3", "links", "unten", "rechts"]


def folien(pfad):
    pr = Presentation()
    for nr in (1, 2):
        f = pr.slides.add_slide(pr.slide_layouts[5])
        f.shapes.title.text = f"Aufgabe {nr}"
        unten = f.shapes.add_textbox(Cm(2), Cm(12), Cm(10), Cm(2))
        unten.text_frame.text = "Begründe deine Antwort."
        oben = f.shapes.add_textbox(Cm(2), Cm(6), Cm(10), Cm(2))
        oben.text_frame.text = f"Berechne {nr} + 5."
        tab = f.shapes.add_table(1, 2, Cm(2), Cm(9), Cm(8), Cm(1)).table
        tab.cell(0, 0).text, tab.cell(0, 1).text = "x", "7"
    pr.save(str(pfad))


def test_powerpoint_von_oben_nach_unten(tmp_path):
    folien(tmp_path / "a.pptx")
    t = teile(lies_text(tmp_path / "a.pptx"))
    assert t[0] == ("Aufgabe 1", "Aufgabe 1\nBerechne 1 + 5.\nx | 7\nBegründe deine Antwort.")
    assert len(t) == 2


@pytest.mark.skipif(not libreoffice(), reason="LibreOffice fehlt")
@pytest.mark.parametrize("alt", ["doc", "ppt"])
def test_alte_formate(tmp_path, alt):
    quelle = tmp_path / f"a.{alt}x"
    if alt == "doc":
        shutil.copy(FIXTURES / "brueche.docx", quelle)
    else:
        folien(quelle)
    subprocess.run([libreoffice(), f"-env:UserInstallation={(tmp_path / 'p').as_uri()}", "--headless", "--convert-to", alt, "--outdir", tmp_path, quelle], check=True, capture_output=True, timeout=90)
    if not (tmp_path / f"a.{alt}").exists():
        pytest.skip(f"Dieses LibreOffice kann kein .{alt} schreiben")
    quelle.unlink()
    t = teile(lies_text(tmp_path / f"a.{alt}"))
    assert ("Runde 347" if alt == "doc" else "Berechne 2 + 5.") in t[-1 if alt == "ppt" else 2][1]


@pytest.mark.skipif(sys.platform != "darwin", reason="textutil gibt es nur auf dem Mac")
def test_doc_auf_dem_mac_ohne_libreoffice(tmp_path, monkeypatch):
    # Nicht über den Modulnamen: Tests mit simuliertem Fenster entladen danach Module aus sys.modules.
    monkeypatch.setitem(lies_text.__globals__, "libreoffice", lambda: None)
    (tmp_path / "a.txt").write_text("Aufgabe 1\nRunde 347 auf Zehner.\nAufgabe 2\nÜbe größere Zahlen.", "utf-8")
    subprocess.run(["/usr/bin/textutil", "-convert", "doc", "-inputencoding", "UTF-8", "-output", tmp_path / "a.doc", tmp_path / "a.txt"], check=True)
    t = teile(lies_text(tmp_path / "a.doc"))
    assert len(t) == 2
    assert "Übe größere Zahlen." in t[1][1]


def test_pdf_mit_zwei_spalten(tmp_path):
    import typst
    (tmp_path / "a.typ").write_text("#set page(columns: 2)\n" + "\n".join(f"Aufgabe {i}: Rechnen \\ Berechne {i} + 5 und schreibe das Ergebnis auf. #v(4cm)\n" for i in range(1, 9)))
    typst.compile(tmp_path / "a.typ", output=tmp_path / "a.pdf")
    t = teile(lies_text(tmp_path / "a.pdf"))
    assert [x[0][:9] for x in t] == [f"Aufgabe {i}" for i in range(1, 9)]
    assert all(f"Berechne {i} + 5 und" in x[1] for i, x in enumerate(t, 1))


def test_text_wird_nie_code():
    assert _stuecke('#eval("1") $\\unbekannt$ kostet 5 $') == [
        {"art": "text", "wert": '#eval("1") '}, {"art": "text", "wert": "$\\unbekannt$"}, {"art": "text", "wert": " kostet 5 $"}]
