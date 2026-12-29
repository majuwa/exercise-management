"""Bilder aus Dateien und Zeichnungen aus Daten."""

import io
import json

import pdfplumber
import pytest
import typst
from conftest import aufgabe
from docx import Document
from docx.shared import Cm
from PIL import Image
from pptx import Presentation
from typer.testing import CliRunner

from uebungsblatt import bilder, cli, einlesen, erzeugen, ki, satz
from uebungsblatt.modelle import Figur

lauf = CliRunner()

FIGUREN = [
    ("zahlenstrahl", [0, 2, 0.25, 0.5, 1.75], ["A", "B"]),
    ("koordinaten", [1, 2, -3, 4], ["P", "Q"]),
    ("geraden", [2, 1, -0.5, 0], ["f", "g"]),
    ("rechteck", [6, 4], ["6 cm", "x"]),
    ("dreieck", [3, 4, 5], []),
    ("kreis", [3], ["r = 3 cm"]),
    ("bruch", [3, 8], []),
    ("balken", [4, 7, 2], ["Mo", "Di", "Mi"]),
]


def bild_bytes(farbe="red", groesse=(300, 200), art="PNG") -> bytes:
    aus = io.BytesIO()
    Image.new("RGB", groesse, farbe).save(aus, art)
    return aus.getvalue()


def test_word_und_powerpoint_merken_bilder(tmp_path):
    d = Document()
    d.add_paragraph("Aufgabe 1")
    d.add_paragraph("Miss das Rechteck.")
    d.add_picture(io.BytesIO(bild_bytes()), width=Cm(4))
    d.add_paragraph("Aufgabe 2")
    d.add_paragraph("Rechne 3 + 4.")
    d.save(tmp_path / "a.docx")
    ordner = tmp_path / "bilder"
    text = einlesen.lies_text(tmp_path / "a.docx", ordner)
    erste, zweite = einlesen.teile(text)
    assert len(bilder.namen(erste[1])) == 1 and not bilder.namen(zweite[1])
    assert (ordner / bilder.namen(text)[0]).is_file()
    assert "[Bild]" in einlesen.lies_text(tmp_path / "a.docx")

    p = Presentation()
    folie = p.slides.add_slide(p.slide_layouts[5])
    folie.shapes.title.text = "Aufgabe 1 Miss das Rechteck"
    folie.shapes.add_picture(io.BytesIO(bild_bytes("blue")), 0, 3_000_000)
    p.save(tmp_path / "a.pptx")
    assert len(bilder.namen(einlesen.lies_text(tmp_path / "a.pptx", ordner))) == 1


def test_pdf_bild_steht_bei_seiner_aufgabe(tmp_path):
    (tmp_path / "p.png").write_bytes(bild_bytes("green"))
    (tmp_path / "s.typ").write_text('Aufgabe 1\n\nMiss das Rechteck.\n\n#image("p.png", width: 4cm)\n\nAufgabe 2\n\nRechne 3 + 4 und erkläre.')
    (tmp_path / "s.pdf").write_bytes(typst.compile(tmp_path / "s.typ", root=tmp_path))
    erste, zweite = einlesen.teile(einlesen.lies_text(tmp_path / "s.pdf", tmp_path / "bilder"))
    assert len(bilder.namen(erste[1])) == 1 and not bilder.namen(zweite[1])


def test_seitenfuellendes_bild_ist_kein_text(tmp_path):
    (tmp_path / "p.png").write_bytes(bild_bytes("gray", (600, 850)))
    (tmp_path / "s.typ").write_text('#set page(margin: 0pt)\n#image("p.png", width: 100%, height: 100%)')
    (tmp_path / "s.pdf").write_bytes(typst.compile(tmp_path / "s.typ", root=tmp_path))
    with pytest.raises(einlesen.Fehler, match="Kein lesbarer Text"):
        einlesen.lies_text(tmp_path / "s.pdf", tmp_path / "bilder")


def test_kaputte_und_winzige_bilder(tmp_path):
    assert bilder.merke(b"kein Bild", tmp_path) is None
    assert bilder.merke(bild_bytes(groesse=(20, 20)), tmp_path) is None
    assert bilder.merke(bild_bytes(groesse=(4000, 2000), art="JPEG"), tmp_path).endswith(".jpg")


@pytest.mark.parametrize(("art", "werte", "namen"), FIGUREN)
def test_jede_zeichnung_laesst_sich_setzen(tmp_path, art, werte, namen):
    a = aufgabe("Zeichnung", "G")
    a["niveaus"]["G"]["figur"] = {"art": art, "werte": werte, "namen": namen}
    b = satz.Blatt(titel="T", fach="M", klasse="6", niveaus=["G"], wunsch="", standards=[], aufgaben=[a], erstellt="")
    assert satz.setze(b, tmp_path / "aus", tmp_path)[0].stat().st_size > 1000


@pytest.mark.parametrize(("art", "werte"), [("dreieck", [1, 2, 10]), ("bruch", [3, 0]), ("zahlenstrahl", [0, 100, 0.1]), ("balken", [1, 2]), ("kreis", [float("nan")])])
def test_unmoegliche_werte(art, werte):
    with pytest.raises(ValueError):
        Figur(art=art, werte=werte)


def antwort(aufgaben, **rest):
    return json.dumps({"titel": "Formen", "aufgaben": aufgaben, **rest})


def test_zeichnungen_werden_gefragt_und_gedruckt(material, umgebung, anbieter):
    z = {"nr": 1, "niveau": "G", "art": "rechteck", "werte": [6, 4], "namen": ["6 cm", "4 cm"]}
    anbieter.antworten = [antwort([aufgabe("Umfang", "G"), aufgabe("Fläche", "G")], zeichnungen=[z, z | {"nr": 2, "art": "dreieck", "werte": [1, 1, 9]}]),
                          antwort([aufgabe("Ersatz", "G")], zeichnungen=[])]
    r = lauf.invoke(cli.app, ["neu", "Rechtecke", "--fach", "M", "-n", "G", "-a", "2", "--zeichnungen", "--ja"])
    assert r.exit_code == 0, r.output
    erste = anbieter.gesendet[0]
    assert "zeichnungen" in erste["response_format"]["json_schema"]["schema"]["properties"]
    assert "zahlenstrahl" in erste["messages"][0]["content"]
    blatt = erzeugen.lies_blatt(umgebung / "material" / "Formen" / "blatt.json")
    assert [a.titel for a in blatt.aufgaben] == ["Umfang", "Ersatz"]
    assert blatt.aufgaben[0].niveaus["G"].figur.werte == [6, 4]
    with pdfplumber.open(umgebung / "material" / "Formen" / "G.pdf") as pdf:
        assert "6 cm" in pdf.pages[0].extract_text()


def test_ohne_zeichnungen_bleibt_die_anfrage_wie_bisher():
    assert ki.mit_zusaetzen(ki.BLATT, False, 0) is ki.BLATT


def test_bild_mit_beschreibung(tmp_path, material, umgebung, anbieter):
    d = Document()
    d.add_paragraph("Aufgabe 1")
    d.add_paragraph("Bestimme den Anteil der Brüche.")
    d.add_picture(io.BytesIO(bild_bytes()), width=Cm(4))
    d.save(material / "kreis.docx")
    assert lauf.invoke(cli.app, ["einlesen", str(material), "--fach", "M"]).exit_code == 0
    nummer = next(t for t in erzeugen.sammlung(cli.ein.lade()).alle() if t.bilder).id
    anbieter.antworten = [antwort([aufgabe("Anteile", "G") | {"bild": "B1"}, aufgabe("Mehr", "G") | {"bild": "B1"}])]
    r = lauf.invoke(cli.app, ["neu", "Brüche", "--fach", "M", "-n", "G", "-a", "2", "--aufgabe", str(nummer), "--bild", f"{nummer}=Rote Fläche", "--ja"])
    assert r.exit_code == 0, r.output
    gesendet = anbieter.gesendet[0]["messages"][1]["content"]
    assert "B1: Rote Fläche" in gesendet and "[Bild]" in gesendet and "[Bild:" not in gesendet
    ordner = umgebung / "material" / "Formen"
    a1, a2 = erzeugen.lies_blatt(ordner / "blatt.json").aufgaben
    assert a1.bild and not a2.bild and a1.bildtext == "Rote Fläche"
    assert (ordner / "bilder" / a1.bild).is_file()
    with pdfplumber.open(ordner / "G.pdf") as pdf:
        assert len(pdf.pages[0].images) == 1

    assert lauf.invoke(cli.app, ["bild", str(ordner), "1"]).exit_code == 0
    with pdfplumber.open(ordner / "G.pdf") as pdf:
        assert not pdf.pages[0].images
    (tmp_path / "eigen.png").write_bytes(bild_bytes("yellow"))
    assert lauf.invoke(cli.app, ["bild", str(ordner), "2", str(tmp_path / "eigen.png")]).exit_code == 0
    with pdfplumber.open(ordner / "G.pdf") as pdf:
        assert len(pdf.pages[0].images) == 1
