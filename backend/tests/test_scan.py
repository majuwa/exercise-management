"""Fotos und Scans. Die echte Texterkennung läuft, wo es eine gibt (in CI auf dem Mac)."""

import shutil

import pytest
import typst
from conftest import FIXTURES
from typer.testing import CliRunner

from uebungsblatt import cli, erzeugen, ocr

lauf = CliRunner()
# Vor dem Ersetzen in conftest.py festgehalten
ECHT = ocr.lies
ERKANNT = "Aufgabe 1\nAddiere die Brüche\nAufgabe 2\nKürze den Bruch"


@pytest.fixture
def erkennung(monkeypatch):
    """Ersetzt die Texterkennung und zählt, wie oft sie lief."""
    laeufe = []
    monkeypatch.setattr(ocr, "lies", lambda daten: laeufe.append(1) or ERKANNT)
    return laeufe


def aufgaben():
    return erzeugen.sammlung(cli.ein.lade()).alle()


def test_scan_wird_gelesen_und_nicht_von_selbst_verwendet(tmp_path, erkennung):
    shutil.copy(FIXTURES / "scan.pdf", tmp_path)
    r = lauf.invoke(cli.app, ["einlesen", str(tmp_path / "scan.pdf"), "--fach", "M"])
    assert r.exit_code == 0, r.output
    alle = aufgaben()
    assert erkennung and [t.titel for t in alle] == ["Aufgabe 1", "Aufgabe 2"] and all(t.ungeprueft for t in alle)
    assert erzeugen.waehle_vorlagen(erzeugen.sammlung(cli.ein.lade()).suche("Brüche"), 3) == []

    (tmp_path / "neu.txt").write_text("Aufgabe 1\nAddiere $\\frac{1}{2}$ und $\\frac{1}{4}$.")
    r = lauf.invoke(cli.app, ["text", str(alle[0].id), "--aus", str(tmp_path / "neu.txt")])
    assert r.exit_code == 0, r.output
    t = aufgaben()[0]
    assert "frac" in t.text and not t.ungeprueft
    # Unveränderte Datei: Die Verbesserung bleibt, auch wenn das Lesen besser geworden ist.
    erzeugen.sammlung(cli.ein.lade())._db().execute("update datei set leser = 0").connection.commit()
    lauf.invoke(cli.app, ["einlesen", str(tmp_path / "scan.pdf")])
    assert "frac" in aufgaben()[0].text and len(erkennung) == 1


def test_fotos_aus_ordnern_nur_auf_wunsch(tmp_path, erkennung):
    (tmp_path / "f").mkdir()
    (tmp_path / "f" / "blatt.jpg").write_bytes(b"egal")
    lauf.invoke(cli.app, ["einlesen", str(tmp_path / "f")])
    assert not erkennung
    lauf.invoke(cli.app, ["einlesen", str(tmp_path / "f"), "--fotos"])
    assert len(erkennung) == 1 and aufgaben()


def test_textstuecke_werden_zeilen():
    kaesten = [(0.2, 0.101, 0.02, "Berechne."), (0.1, 0.1, 0.02, "1."), (0.1, 0.2, 0.02, "2. Kürze.")]
    assert ocr.ordne(kaesten) == ["1. Berechne.", "2. Kürze."]


@pytest.mark.skipif(not ocr.verfuegbar(), reason="keine Texterkennung auf diesem Computer")
def test_echte_texterkennung(tmp_path):
    (tmp_path / "s.typ").write_text('#set page(width: 12cm, height: 6cm)\n#set text(16pt)\nAufgabe 1\n\nBerechne die Fläche des Rechtecks.')
    text = ECHT(typst.compile(tmp_path / "s.typ", format="png", ppi=200))
    assert "Aufgabe 1" in text and "Fläche" in text


def test_nur_erkannte_seiten_werden_markiert_und_keine_geht_sonst_verloren(tmp_path, monkeypatch):
    from PIL import Image

    Image.new("RGB", (600, 850), "gray").save(tmp_path / "p.png")
    (tmp_path / "s.typ").write_text('#set page(margin: 1cm)\nAufgabe 1\n\nRechne drei plus vier aus.\n#page(margin: 0pt, image("p.png", width: 100%, height: 100%))')
    (tmp_path / "s.pdf").write_bytes(typst.compile(tmp_path / "s.typ", root=tmp_path))
    monkeypatch.setattr(ocr, "lies", lambda daten: "Übung 2\nNur erkannt")
    lauf.invoke(cli.app, ["einlesen", str(tmp_path / "s.pdf")])
    assert [t.ungeprueft for t in aufgaben()] == [False, True]

    def keine(daten):
        raise ocr.Fehler("Tesseract fehlt.")

    monkeypatch.setattr(ocr, "lies", keine)
    lauf.invoke(cli.app, ["entfernen", str(tmp_path / "s.pdf")])
    r = lauf.invoke(cli.app, ["einlesen", str(tmp_path / "s.pdf")])
    assert "Seite 2 wurde nicht gelesen" in r.output and [t.titel for t in aufgaben()] == ["Aufgabe 1"]
