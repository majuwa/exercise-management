"""Modelle zum Erzeugen und Prüfen wählen, mit Preisen."""

import copy

import httpx
import pytest
from conftest import MODELLE, aufgabe, urteil
from nicegui import ui
from nicegui.testing import User
from test_ablauf import uebung

from uebungsblatt import einstellungen as ein
from uebungsblatt import gui, ki


def eintrag(id: str, preis: float) -> dict:
    neu = copy.deepcopy(MODELLE["data"][0])
    neu["id"] = id
    neu["endpoints"][0]["pricing"] = {"input_cost_per_token": preis, "output_cost_per_token": preis * 3}
    return neu


@pytest.fixture
def mehr_modelle(anbieter, monkeypatch):
    monkeypatch.setitem(MODELLE, "data", [eintrag("teuer", 1e-6), eintrag("billig", 1e-8), *MODELLE["data"]])
    return anbieter


def wahl(user: User, marke: str) -> ui.select:
    return next(iter(user.find(marker=marke).elements))


def test_nur_modelle_die_direkt_antworten():
    basis = {"supported_parameters": ["structured_outputs"], "pricing": {"prompt": "1e-7", "completion": "2e-7"}}
    daten = [basis | {"id": "a", "endpoints": ["/api/v1/chat/completions"]}, basis | {"id": "a:batch", "endpoints": ["/api/v1/batches"]}, basis | {"id": "ohne-angabe"}]
    z = ki.Zugang("openrouter", transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": daten})))
    assert {m.id for m in z.modelle()} == {"a", "ohne-angabe"}


def test_eigenes_pruefmodell_in_der_kommandozeile(material, umgebung, mehr_modelle):
    assert "Modell mistral-5-flash" in uebung("einstellen")
    assert "Modell teuer" in uebung("einstellen", "--pruefmodell", "teuer")
    mehr_modelle.antworten = [[aufgabe("Tore")], urteil()]
    aus = uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja", "--pruefen")
    assert "(mistral-5-flash über Eden AI)" in aus
    assert "(teuer)" in aus
    assert [g["model"] for g in mehr_modelle.gesendet] == ["mistral-5-flash", "teuer"]
    assert "teuer über" in uebung("pruefen", umgebung / "material" / "Brüche im Stadion", "--vorschau")
    uebung("einstellen", "--pruefmodell", "", "--modell", "billig")
    assert ein.lade().pruefmodell == "billig"


def test_fehlendes_pruefmodell_verhindert_das_erzeugen_nicht(material, umgebung, anbieter):
    uebung("einstellen", "--pruefmodell", "weg")
    anbieter.antworten = [[aufgabe("Tore")]]
    aus = uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja", "--pruefen")
    assert "Prüfung nicht möglich" in aus
    assert "KI-Prüfung ist nicht gelungen: Das Modell „weg“" in aus
    assert (umgebung / "material" / "Brüche im Stadion" / "Lösungen.pdf").is_file()
    assert len(anbieter.gesendet) == 1


async def test_im_fenster_waehlen(user: User, material, mehr_modelle):
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Einstellungen").click()
    await user.should_see("3 Modelle, günstigste zuerst", retries=30)
    modell, pruefmodell = wahl(user, "modell"), wahl(user, "pruefmodell")
    assert list(modell.options) == ["billig", "mistral-5-flash", "teuer"]
    assert "US-Cent" in modell.options["billig"]
    assert list(pruefmodell.options) == ["", "billig", "mistral-5-flash", "teuer"]
    assert (modell.value, pruefmodell.value) == ("mistral-5-flash", "")
    modell.value, pruefmodell.value = "billig", "teuer"
    # Eine noch nicht gespeicherte Wahl übersteht einen Blick auf einen anderen Reiter.
    user.find("Sammlung").click()
    user.find("Einstellungen").click()
    assert modell.value == "billig"
    user.find(kind=ui.button, content="Speichern").click()
    e = ein.lade()
    assert (e.modell, e.pruefmodell, e.modell_openrouter) == ("billig", "teuer", "mistralai/mistral-5-flash")

    user.find("Neues Blatt").click()
    user.find("Was soll entstehen?").type("Brüche addieren")
    user.find("Passendes suchen").click()
    await user.should_see("(billig)", retries=30)
    user.find(kind=ui.checkbox, content="Danach von der KI prüfen lassen").click()
    await user.should_see("(teuer)")


async def test_anbieter_wechseln_und_liste_ohne_verbindung(user: User, mehr_modelle, monkeypatch):
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Einstellungen").click()
    await user.should_see("3 Modelle", retries=30)

    def getrennt(self):
        raise ki.Fehler("Keine Verbindung.")

    monkeypatch.setattr(ki.Zugang, "_lade_modelle", getrennt)
    next(iter(user.find(kind=ui.radio, content="OpenRouter").elements)).value = "openrouter"
    await user.should_see("Keine Verbindung.", retries=30)
    modell = wahl(user, "modell")
    assert modell.options == {"mistralai/mistral-5-flash": "mistralai/mistral-5-flash"}
    user.find(kind=ui.button, content="Speichern").click()
    assert (ein.lade().anbieter, ein.lade().modell) == ("openrouter", "mistralai/mistral-5-flash")

    # Beim nächsten Öffnen wird es noch einmal versucht. Eine Wahl, die es nicht mehr gibt, bleibt sichtbar.
    monkeypatch.setattr(ki.Zugang, "_lade_modelle", lambda self: [ki.Modell("neu", 1e-7, 1e-7)])
    user.find("Sammlung").click()
    user.find("Einstellungen").click()
    await user.should_see("1 Modelle", retries=30)
    assert modell.options["mistralai/mistral-5-flash"] == "mistralai/mistral-5-flash (nicht verfügbar)"
