import ast
import json
import string
from pathlib import Path

import pytest
from nicegui import ui
from nicegui.testing import User

import uebungsblatt
from uebungsblatt import einstellungen as ein
from uebungsblatt import gui, texte

QUELLE = Path(uebungsblatt.__file__).parent


def _texte() -> set[str]:
    return {k.args[0].value for d in QUELLE.glob("*.py") for k in ast.walk(ast.parse(d.read_text("utf-8")))
            if isinstance(k, ast.Call) and getattr(k.func, "id", "") == "txt"}


def _felder(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}


def test_jeder_text_ist_uebersetzt():
    en = json.loads((QUELLE / "sprachen" / "en.json").read_text("utf-8"))
    assert set(en) == _texte()
    ohne_werte = {t for t in en if "$\\frac" in t}
    assert not [t for t, e in en.items() if t not in ohne_werte and _felder(t) != _felder(e)]


@pytest.mark.parametrize("name", ["Fehler", "notify", "label", "button"])
def test_kein_fester_text_an_der_uebersetzung_vorbei(name):
    # Der Name der App und die Sprachwahl sind in jeder Sprache gleich.
    erlaubt = {"Übungsblatt", "Sprache / Language"}
    fest = [k.args[0].value for d in QUELLE.glob("*.py") for k in ast.walk(ast.parse(d.read_text("utf-8")))
            if isinstance(k, ast.Call) and getattr(k.func, "id", getattr(k.func, "attr", "")) == name and k.args and isinstance(k.args[0], ast.Constant)]
    assert set(fest) <= erlaubt


def test_geld_in_beiden_sprachen():
    assert (texte.geld(0.00064), texte.geld(1.5)) == ("0,064 US-Cent", "1,50 $")
    texte.setze_sprache("en")
    assert (texte.geld(0.00064), texte.geld(1.5)) == ("0.064 US cents", "1.50 $")


async def test_sprache_im_fenster_wechseln(user: User, umgebung, anbieter):
    gui.richte_ein("k")
    await user.open("/?k=k")
    await user.should_see("Neues Arbeitsblatt")
    user.find("Einstellungen").click()
    next(iter(user.find(kind=ui.radio, content="English").elements)).value = "en"
    assert ein.lade().sprache == "en"
    # Die Seite lädt sich selbst neu.
    await user.should_see("New worksheet", retries=30)
    await user.should_not_see("Neues Arbeitsblatt")
    user.find("Find matches").click()
    await user.should_see("Please describe briefly", retries=30)
    user.find("Settings").click()
    await user.should_see("API key")
    next(iter(user.find(kind=ui.radio, content="Deutsch").elements)).value = "de"
    await user.should_see("Neues Arbeitsblatt", retries=30)
