"""Der ganze Weg über die Kommandozeile, mit einem nachgestellten KI-Anbieter."""

import json
import sqlite3
from contextlib import closing

import pdfplumber
import pytest
from conftest import aufgabe
from typer.testing import CliRunner

from uebungsblatt import einstellungen, erzeugen
from uebungsblatt.cli import app


def uebung(*args, code=0):
    r = CliRunner().invoke(app, [str(a) for a in args])
    assert r.exit_code == code, r.output + repr(r.exception)
    return r.output


def text(pfad):
    with pdfplumber.open(pfad) as pdf:
        return "\n".join(s.extract_text() for s in pdf.pages)


def test_vom_ordner_zum_pdf(material, umgebung, anbieter):
    aus = uebung("einlesen", material, "--fach", "M", "--klasse", "6")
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


def test_vorlage_von_hand_waehlen(material, anbieter):
    uebung("einlesen", material)
    assert "1 Dateien unverändert" in uebung("einlesen", material)
    aus = uebung("neu", "Brüche", "-f", "M", "--aufgabe", 2, "--vorschau")
    assert "Kürze die Brüche" in aus
    assert "Addiere die Brüche" not in aus
    assert "gibt es in der Sammlung nicht" in uebung("neu", "Brüche", "-f", "M", "--aufgabe", 99, "--ja", code=1)
    assert anbieter.gesendet == []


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
    uebung("einlesen", material)
    (material / "brueche.txt").write_text("Aufgabe 1\nMultipliziere Dezimalzahlen.")
    assert "1 Dateien gelesen, 1 Aufgaben" in uebung("einlesen", material)
    aus = uebung("sammlung")
    assert aus.count("brueche.txt") == 1
    uebung("entfernen", material)
    assert "Nichts gefunden" in uebung("sammlung")
    assert (material / "brueche.txt").exists()


def test_ordner_mit_datei(material, umgebung, anbieter):
    assert "Angelegt" in uebung("vorbereiten", material)
    assert "gibt es schon" in uebung("vorbereiten", material, code=1)
    datei = material / "uebung.toml"
    # Die unveränderte Vorlage ist gültig.
    assert "Addiere die Brüche" in uebung("los", material, "--vorschau")

    (material / "Buch").mkdir()
    (material / "Buch" / "seite.txt").write_text("Aufgabe 1\nBrüche aus dem Buch erweitern.")
    (material / "Buch" / "uebung.toml").write_text('fach = "D"')
    datei.write_text("""fach = "M"\nklasse = 6
[[blatt]]\nwunsch = "Brüche"\nanzahl = 1\nniveau = "G"
[[blatt]]\nwunsch = "Unmöglich"\nstandards = ["9.9 (9)"]
[[blatt]]\nwunsch = "Zahlen runden"\nanzahl = 1\n""", "utf-8")
    anbieter.antworten = [[aufgabe("A", "G")], [aufgabe("B")]]
    aus = uebung("los", material, "--ja", code=1)
    assert "Den Standard „9.9 (9)“ gibt es" in aus
    assert "Blatt 3 von 3" in aus
    gesendet = [g["messages"][1]["content"] for g in anbieter.gesendet]
    assert len(gesendet) == 2
    assert "Klasse 6. Niveaus: G." in gesendet[0]
    assert "Addiere die Brüche" in gesendet[0]
    assert "aus dem Buch" not in "".join(gesendet)
    assert "seite.txt" in uebung("sammlung", "--fach", "D")
    assert "seite.txt" not in uebung("sammlung", "--fach", "M")


@pytest.mark.parametrize(("inhalt", "meldung"), [
    ("fach = M", "nicht lesbar"), ('fahc = "M"', "„fahc“: Diese Angabe gibt es nicht"),
    ('fach = "M"\n[[blatt]]\nanzahl = 2', "blatt > 1 > wunsch“: Diese Angabe fehlt"), ('fach = "M"\n[[blatt]]\nwunsch = "x"\nniveau = "X"', "Als Niveau gehen"),
    ('fach = "M"', "kein Abschnitt"), ('[[blatt]]\nwunsch = "x"', "fehlt das Fach")])
def test_fehler_in_der_datei(material, anbieter, inhalt, meldung):
    (material / "uebung.toml").write_text(inhalt, "utf-8")
    assert meldung in uebung("los", material, code=1).replace("\n", " ")
    assert anbieter.gesendet == []


@pytest.mark.parametrize("gewaehlt", ["M", "mathematik", "SEK1-M-V2"])
@pytest.mark.parametrize("eingelesen", ["M", "Mathematik", ""])
def test_fach_als_kuerzel_name_oder_kennung(material, eingelesen, gewaehlt):
    e = einstellungen.lade()
    erzeugen.sammlung(e).einlesen([material], eingelesen, "6")
    assert erzeugen.vorschlaege(e, "Brüche", fach=gewaehlt, klasse="6", niveaus=["G"])[1]


def test_aeltere_sammlung_wird_umgestellt(material, anbieter):
    datei = einstellungen.datenordner() / "sammlung.sqlite"
    datei.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(datei)) as db, db:
        db.executescript("""
            create table datei (id integer primary key, pfad text unique not null, pruefsumme text not null,
              herkunft text not null, fach text not null, klasse text not null);
            create table aufgabe (id integer primary key, datei integer not null references datei(id) on delete cascade,
              nr integer not null, titel text not null, text text not null);
            insert into datei values (1, '/alt/seite.txt', 'x', 'verlag', 'M', '6');
            insert into aufgabe values (1, 1, 1, 'Aufgabe 1', 'Brüche erweitern.');""")
    assert "1 Dateien gelesen" in uebung("einlesen", material)
    assert "Brüche erweitern." in uebung("neu", "Brüche erweitern", "-f", "M", "-k", "6", "--vorschau")


def test_kommandozeile_auf_englisch(material):
    assert "Folder:" in uebung("einstellen", "--sprache", "en")
    assert "Files read: 1, tasks found: 3" in uebung("einlesen", material)
    assert "No curriculum is loaded for “XY”" in uebung("plan", "suchen", "Brüche", "--fach", "XY", code=1)
    assert "Ordner:" in uebung("einstellen", "--sprache", "de")
