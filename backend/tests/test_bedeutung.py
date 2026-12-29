"""Die Suche nach Bedeutung mit einem nachgestellten Sprachmodell. Das echte misst suchqualitaet.py."""

import asyncio
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import httpx
import numpy as np
import pytest
from nicegui.testing import User
from typer.testing import CliRunner

from uebungsblatt import cli, dienst, erzeugen, gui
from uebungsblatt import einstellungen as ein
from uebungsblatt.bedeutung import MODELL, Bedeutung, Modelldatei, Sprachmodell
from uebungsblatt.modelle import Fehler
from uebungsblatt.suche import verbinde

INHALT = {"/m/tokenizer.json": b"wort" * 10, "/m/onnx/netz.onnx": b"netz" * 1000}
KLEIN = Sprachmodell("klein", "https://modell.test/m", tuple(Modelldatei(p.removeprefix("/m/"), len(d), hashlib.sha256(d).hexdigest()) for p, d in INHALT.items()), "frage: ", "text: ", 0, 1)


def _netz(inhalt=INHALT):
    return httpx.MockTransport(lambda r: httpx.Response(200, content=inhalt[r.url.path]) if r.url.path in inhalt else httpx.Response(404))


class FalscheBedeutung(Bedeutung):
    """Kennt drei Themen und merkt sich, welche Texte berechnet wurden."""

    THEMEN = (("bruch", "brüche", "anteil"), ("vokabeln", "fremdsprache"), ("zufall", "würfel"))

    def __init__(self, ordner: Path):
        super().__init__(ordner, KLEIN)
        self.berechnet: list[str] = []

    def lade_modell(self, fortschritt=lambda t: None, transport=None):
        super().lade_modell(fortschritt, transport or _netz())

    def _rechne(self, texte):
        self.berechnet += texte
        return np.array([[float(any(w in t.lower() for w in thema)) for thema in self.THEMEN] for t in texte], np.float32)


@pytest.fixture
def bedeutung(monkeypatch, umgebung):
    b = FalscheBedeutung(ein.datenordner())
    monkeypatch.setattr(erzeugen, "gemerkte_bedeutung", lambda: b)
    return b


def _vektoren(b) -> int:
    with closing(sqlite3.connect(b._speicher)) as db:
        return db.execute("select count(*) from vektor").fetchone()[0]


def test_modell_laden(tmp_path):
    b, stand = Bedeutung(tmp_path, KLEIN), []
    assert not b.vorhanden()
    b.lade_modell(stand.append, _netz())
    assert b.vorhanden()
    assert stand[-1] == "Sprachmodell wird geladen: 100 %"
    # Vorhandene Dateien werden nicht noch einmal geholt.
    b.lade_modell(transport=_netz({}))


@pytest.mark.parametrize(("inhalt", "meldung"), [(INHALT | {"/m/onnx/netz.onnx": b"halb"}, "nicht vollständig"), ({}, "Internetverbindung")])
def test_kaputtes_modell_wird_nicht_verwendet(tmp_path, inhalt, meldung):
    b = Bedeutung(tmp_path, KLEIN)
    with pytest.raises(Fehler, match=meldung):
        b.lade_modell(transport=_netz(inhalt))
    assert not b.vorhanden()
    assert not list(tmp_path.rglob("*.teil"))


def test_unlesbares_modell_wird_erklaert(tmp_path):
    b = Bedeutung(tmp_path, KLEIN)
    b.lade_modell(transport=_netz())
    with pytest.raises(Fehler, match="lässt sich nicht öffnen"):
        b.naehe("x", "Frage", ["Text"])


def test_echtes_modell_ist_festgelegt():
    # Der Stand steht in der Adresse, sonst könnten sich Vektoren und Prüfsummen unbemerkt ändern.
    assert len(MODELL.quelle.rsplit("/", 1)[1]) == 40
    assert all(len(d.sha256) == 64 and d.groesse for d in MODELL.dateien)


def test_verbinden():
    assert verbinde([(1, 8.0), (0, 2.0)], [0.0, 0.0, 1.0, 0.05]) == [(2, 0.8), (1, pytest.approx(0.2))]
    assert verbinde([], [0.0, 0.0]) == []


def test_findet_ohne_gleiches_wort(bedeutung, material):
    e = ein.lade()
    dienst.lies_ein(e, [material])
    assert erzeugen.sammlung(e).suche("Fremdsprache") == []
    assert bedeutung.berechnet == []

    e = dienst.stelle_suche_ein(e, "lokal")
    assert ein.lade().suche == "lokal"
    # Aufgaben und Standards sind sofort vorbereitet; beim Suchen kommt nur die Frage dazu.
    bedeutung.berechnet.clear()
    assert [t.titel for t in erzeugen.sammlung(e).suche("Fremdsprache")] == ["Aufgabe 3"]
    standards, _ = erzeugen.vorschlaege(e, "Anteil", fach="M", klasse="6", niveaus=["G"])
    assert standards
    assert set(bedeutung.berechnet) == {"frage: Fremdsprache", "frage: Anteil"}


def test_vektoren_folgen_der_sammlung(bedeutung, material):
    e = dienst.stelle_suche_ein(ein.lade(), "lokal")
    vorher = _vektoren(bedeutung)
    dienst.lies_ein(e, [material])
    assert _vektoren(bedeutung) == vorher + 3
    bedeutung.berechnet.clear()
    (material / "brueche.txt").write_text("Aufgabe 1\nAddiere die Brüche: 1/2 + 1/4\nAufgabe 2\nWürfle zehnmal.")
    dienst.lies_ein(e, [material])
    assert len(bedeutung.berechnet) == 1
    assert _vektoren(bedeutung) == vorher + 2
    dienst.entferne(e, material)
    assert _vektoren(bedeutung) == vorher


def test_ausschalten_gibt_platz_frei(bedeutung, material):
    e = dienst.stelle_suche_ein(ein.lade(), "lokal")
    dienst.lies_ein(e, [material])
    e = dienst.stelle_suche_ein(e, "wort")
    assert ein.lade().suche == "wort"
    assert not bedeutung.vorhanden()
    assert not (ein.datenordner() / "vektoren.sqlite").exists()
    assert erzeugen.sammlung(e).suche("Brüche")


def test_ohne_modell_bleibt_die_wortsuche(bedeutung, material):
    e = ein.lade().model_copy(update={"suche": "lokal"})
    dienst.lies_ein(e, [material])
    assert erzeugen.sammlung(e).suche("Brüche")
    assert bedeutung.berechnet == []


def test_misslungenes_laden_schaltet_nichts_um(bedeutung, monkeypatch):
    monkeypatch.setattr(bedeutung, "lade_modell", lambda f: Bedeutung.lade_modell(bedeutung, f, _netz({})))
    a = CliRunner().invoke(cli.app, ["einstellen", "--suche", "lokal"])
    assert a.exit_code == 1
    assert ein.lade().suche == "wort"


async def test_im_fenster_einschalten(user: User, bedeutung, material, anbieter):
    dienst.lies_ein(ein.lade(), [material])
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Einstellungen").click()
    user.find("Laden und einschalten").click()
    await user.should_see("Die Suche nach Bedeutung ist an.", retries=30)
    await user.should_see("Ausschalten und Sprachmodell löschen")
    user.find("Sammlung").click()
    user.find("Sammlung durchsuchen").type("Fremdsprache")
    for _ in range(50):
        zeilen = [z["titel"] for z in next(iter(user.find(kind=gui.ui.table).elements)).rows]
        if zeilen == ["Aufgabe 3"]:
            break
        await asyncio.sleep(0.05)
    assert zeilen == ["Aufgabe 3"]
