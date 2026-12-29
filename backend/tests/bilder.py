"""Nimmt die Bilder für die Handbücher auf. Vorher in einem zweiten Terminal: uv run python tests/demo.py

    uv run --with playwright playwright install chromium       # einmalig
    uv run --with playwright python tests/bilder.py            # Deutsch
    uv run --with playwright python tests/bilder.py en         # Englisch, dafür die Demo neu starten
"""

import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

WURZEL = Path(__file__).parents[2]
ENGLISCH = sys.argv[1:] == ["en"]
ZIEL = WURZEL / "docs" / "bilder" / ("en" if ENGLISCH else "")
TEXTE = json.loads((WURZEL / "backend/src/uebungsblatt/sprachen/en.json").read_text("utf-8")) if ENGLISCH else {}


def text(deutsch: str) -> str:
    """Der Text, wie er in der gewählten Sprache im Fenster steht."""
    return TEXTE.get(deutsch, deutsch)


def nimm_auf(p: Page) -> None:
    def bild(name: str) -> None:
        p.mouse.move(1235, 835)
        p.wait_for_timeout(600)
        p.screenshot(path=ZIEL / f"{name}.png")

    def reiter(name: str) -> None:
        p.get_by_role("tab", name=text(name), exact=True).click()

    def knopf(name: str) -> None:
        p.get_by_role("button", name=text(name), exact=True).click()

    p.goto("http://127.0.0.1:8123/?k=demo")
    if ENGLISCH:
        p.get_by_role("tab", name="Einstellungen").click()
        p.get_by_role("radio", name="English").click()
    p.get_by_text(text("Neues Arbeitsblatt"), exact=True).wait_for()
    bild("1-start")

    reiter("Einstellungen")
    knopf("Fächerliste holen")
    p.get_by_text(re.compile("Fachpläne verfügbar|curricula available")).wait_for()
    p.get_by_role("combobox", name=text("Fach")).last.fill("Mathematik")
    p.get_by_role("option", name="Mathematik (V2)").click()
    knopf("Laden")
    p.get_by_text(re.compile("Standards geladen|standards loaded")).wait_for(timeout=90000)
    bild("2-einstellungen")
    # Der Knopf unter der Auswahl, damit die offene Liste noch Platz hat.
    knopf_speichern = p.get_by_role("button", name=text("Speichern"), exact=True)
    knopf_speichern.scroll_into_view_if_needed()
    p.get_by_role("combobox", name=text("Modell zum Erzeugen")).click()
    p.get_by_role("option").first.wait_for()
    bild("11-modelle")
    p.keyboard.press("Escape")

    reiter("Sammlung")
    p.get_by_label(text("Ordner oder Datei")).fill("~/Documents/Mathe")
    knopf("Einlesen")
    p.get_by_text(re.compile("Dateien gelesen|Files read")).wait_for()
    bild("3-sammlung")

    reiter("Neues Blatt")
    p.get_by_label(text("Was soll entstehen?")).fill("Bruchrechnung, Thema Fußball")
    p.get_by_label(text("Klasse")).first.click()
    p.get_by_role("option", name="6", exact=True).click()
    p.get_by_label(text("Aufgaben"), exact=True).first.fill("3")
    bild("4-wunsch")
    p.get_by_role("button", name=text("Passendes suchen")).click()
    p.get_by_text(re.compile("^(Etwa|About) ")).wait_for()
    p.set_viewport_size({"width": 1240, "height": 1180})
    bild("5-auswahl")
    p.set_viewport_size({"width": 1240, "height": 840})

    p.get_by_role("button", name=text("Arbeitsblatt erzeugen")).click()
    p.locator(".q-img__image").first.wait_for()
    # Die Meldung am unteren Rand verschwindet nach einigen Sekunden.
    p.wait_for_function("!document.querySelector('.q-notification')")
    bild("6-vorschau")

    p.get_by_role("button", name=text("Aufgabe {nummer} bearbeiten").format(nummer=1)).click()
    p.get_by_text(re.compile("Drei Unterstriche|Three underscores")).wait_for()
    bild("7-bearbeiten")

    p.get_by_role("button", name=text("Abbrechen"), exact=True).click()
    # Die Namen der Knöpfe enthalten auch ihr Symbol.
    p.get_by_role("button", name=text("Prüfen lassen")).click()
    knopf("Prüfung starten")
    p.get_by_role("button", name=text("Übernehmen"), exact=True).wait_for()
    p.locator(".q-img__image").first.wait_for()
    p.wait_for_function("!document.querySelector('.q-notification')")
    bild("9-pruefung")

    reiter("Einstellungen")
    p.get_by_role("button", name=text("Beschreibungen speichern"), exact=True).scroll_into_view_if_needed()
    bild("10-beschreibungen")

    reiter("Neues Blatt")
    knopf("Klassenarbeit")
    p.get_by_label(text("Aufgaben"), exact=True).last.fill("3")
    p.get_by_label(text("Arbeitszeit in Minuten")).fill("20")
    p.get_by_role("button", name=text("Passendes suchen")).click()
    p.get_by_text(re.compile("^(Etwa|About) ")).wait_for()
    bild("12-klassenarbeit-wunsch")
    p.get_by_role("button", name=text("Klassenarbeit erzeugen")).click()
    p.get_by_role("button", name=text("Angaben ändern")).wait_for()
    p.locator(".q-img__image").first.wait_for()
    p.wait_for_function("!document.querySelector('.q-notification')")
    bild("13-klassenarbeit")

    reiter("Neues Blatt")
    knopf("Folien")
    p.get_by_label(text("Was soll entstehen?")).fill("Brüche addieren")
    p.get_by_label(text("Folien"), exact=True).last.fill("5")
    p.get_by_role("button", name=text("Passendes suchen")).click()
    p.get_by_text(re.compile("^(Etwa|About) ")).wait_for()
    p.get_by_role("button", name=text("Folien erzeugen")).click()
    p.wait_for_function("document.querySelectorAll('.q-img__image').length > 5")
    p.wait_for_function("!document.querySelector('.q-notification')")
    bild("8-folien")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        seite = browser.new_page(viewport={"width": 1240, "height": 840}, device_scale_factor=2)
        seite.set_default_timeout(20000)
        nimm_auf(seite)
        browser.close()
