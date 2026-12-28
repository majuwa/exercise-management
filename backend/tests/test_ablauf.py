"""Der ganze Weg über die Kommandozeile, mit einem nachgestellten KI-Anbieter."""

import json
import shutil

import pdfplumber
import pytest
from conftest import FIXTURES, aufgabe
from typer.testing import CliRunner

from uebungsblatt import bildungsplan as bp
from uebungsblatt.cli import app


def uebung(*args, code=0):
    r = CliRunner().invoke(app, [str(a) for a in args])
    assert r.exit_code == code, r.output + repr(r.exception)
    return r.output


def text(pfad):
    with pdfplumber.open(pfad) as pdf:
        return "\n".join(s.extract_text() for s in pdf.pages)


@pytest.fixture
def material(tmp_path, umgebung):
    ordner = tmp_path / "Schule"
    ordner.mkdir()
    (ordner / "brueche.txt").write_text("Aufgabe 1\nAddiere die Brüche: 1/2 + 1/4\nAufgabe 2\nKürze die Brüche 4/8 und 6/9.\nAufgabe 3\nSchreibe die Vokabeln ab.")
    (ordner / "~$brueche.docx").write_text("Sperrdatei")
    shutil.copy(FIXTURES / "scan.pdf", ordner)
    s = bp.lies_bereichsseite((FIXTURES / "m-v2-bereich.html").read_text("utf-8"))
    bp.speichere(bp.Bildungsplan(id="SEK1-M-V2", code="M", fach="Mathematik", version="V2", quelle="", importiert="", bereiche=[bp.Bereich(nr="3.1.1", titel="Zahl", stufe="5-6", standards=s)]), umgebung)
    return ordner


def test_vom_ordner_zum_pdf(material, umgebung, anbieter):
    aus = uebung("einlesen", material, "--herkunft", "eigen", "--fach", "M", "--klasse", "6")
    assert "1 Dateien gelesen, 3 Aufgaben" in aus
    assert "scan.pdf: Kein lesbarer Text" in aus

    aus = uebung("neu", "Bruchrechnung, Thema Fußball", "-f", "M", "-k", "6", "-a", 2, "--vorschau")
    assert anbieter.gesendet == []
    assert "Addiere die Brüche" in aus
    assert "Vokabeln" not in aus

    anbieter.antworten = [[aufgabe("Tore"), aufgabe("Tickets")]]
    aus = uebung("neu", "Bruchrechnung, Thema Fußball", "-f", "Mathematik", "-k", "6", "-a", 2, "--ja")
    g = anbieter.gesendet[0]
    assert g["url"] == "https://api.eu.edenai.run/v3/chat/completions"
    assert g["auth"] == "Bearer sk-geheim"
    assert g["reasoning_effort"] == "low"
    assert len(g["messages"][1]["content"]) < 2500
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert sorted(p.name for p in ordner.iterdir()) == ["E.pdf", "G.pdf", "Lösungen.pdf", "M.pdf", "blatt.json"]
    assert "Aufgabe 1: Tore" in text(ordner / "G.pdf")
    assert "Lösung" not in text(ordner / "G.pdf")
    assert "7" in text(ordner / "Lösungen.pdf")

    # Gleiche Anfrage: kein zweites Senden, kein Überschreiben.
    assert "ohne neue Kosten" in uebung("neu", "Bruchrechnung, Thema Fußball", "-f", "Mathematik", "-k", "6", "-a", 2, "--ja")
    assert len(anbieter.gesendet) == 1
    assert (umgebung / "material" / "Brüche im Stadion (2)").is_dir()

    # Von Hand ändern und mit eigenem Layout neu setzen.
    b = json.loads((ordner / "blatt.json").read_text("utf-8"))
    b["titel"] = "Brüche #1 *im* Zoo"
    b["aufgaben"][0]["niveaus"]["G"]["items"][1]["l"] = "8"
    (ordner / "blatt.json").write_text(json.dumps(b), "utf-8")
    uebung("layout", "neu", "schule")
    layout = umgebung / "layouts" / "schule" / "layout.typ"
    layout.write_text(layout.read_text("utf-8").replace("[Name:", "[Gemeinschaftsschule Musterstadt, Name:"), "utf-8")
    aus = uebung("pdf", ordner, "--layout", "schule")
    assert "Ergebnis stimmt nicht: Aufgabe 1, Niveau G, b)" in aus
    t = text(ordner / "G.pdf")
    assert "Brüche #1 *im* Zoo" in t
    assert "Gemeinschaftsschule Musterstadt" in t
    assert "Bitte prüfen" in text(ordner / "Lösungen.pdf")


def test_verlagsmaterial_wird_nie_gesendet(material, anbieter):
    assert "gelten neue Dateien als Verlagsmaterial" in uebung("einlesen", material)
    anbieter.antworten = [[aufgabe("A")]]
    assert "2 passende Aufgaben sind Verlagsmaterial" in uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja")
    assert "Addiere" not in anbieter.gesendet[0]["messages"][1]["content"]
    assert "Verlagsmaterial und wird nicht" in uebung("neu", "Brüche", "-f", "M", "--aufgabe", 1, "--ja", code=1)
    assert len(anbieter.gesendet) == 1
    # Die Herkunft lässt sich ohne neues Einlesen ändern.
    assert "1 Dateien unverändert" in uebung("einlesen", material, "--herkunft", "eigen")
    assert "Addiere" in uebung("neu", "Brüche", "-f", "M", "--vorschau")


def test_fehlende_aufgaben_werden_einmal_nachgefragt(material, anbieter):
    anbieter.antworten = [[aufgabe("A"), aufgabe("ohne E", "GM")], [aufgabe("B")]]
    uebung("neu", "Brüche", "-f", "M", "-a", 2, "--ja")
    assert "Erstelle genau 1 Aufgabe." in anbieter.gesendet[1]["messages"][1]["content"]
    assert "nicht wiederholen: A" in anbieter.gesendet[1]["messages"][1]["content"]
    anbieter.antworten = ["kein JSON", "wieder nicht"]
    assert "zweimal keine brauchbaren" in uebung("neu", "Brüche kürzen", "-f", "M", "-a", 2, "--ja", code=1)


def test_grenze_und_fehler(material, umgebung, anbieter):
    uebung("einstellen", "--limit", "0.0001")
    assert "nichts gesendet" in uebung("neu", "Brüche", "-f", "M", "--ja", code=1)
    assert anbieter.gesendet == []
    uebung("einstellen", "--limit", "5")
    anbieter.antworten = [451]
    assert "in der EU nicht verfügbar" in uebung("neu", "Brüche", "-f", "M", "--ja", code=1)
    assert not (umgebung / "material").exists()


def test_geaenderte_datei_und_entfernen(material):
    uebung("einlesen", material, "--herkunft", "eigen")
    (material / "brueche.txt").write_text("Aufgabe 1\nMultipliziere Dezimalzahlen.")
    assert "1 Dateien gelesen, 1 Aufgaben" in uebung("einlesen", material)
    aus = uebung("sammlung")
    assert aus.count("brueche.txt") == 1
    assert "eigen" in aus
    uebung("entfernen", material)
    assert "Nichts gefunden" in uebung("sammlung")
    assert (material / "brueche.txt").exists()
