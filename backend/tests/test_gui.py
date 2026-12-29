"""Die Oberfläche, bedient mit simulierten Klicks."""

import asyncio
import json

from conftest import aufgabe, folie
from nicegui import ui
from nicegui.testing import User

from uebungsblatt import gui


def anfrage(user):
    return next(iter(user.find(marker="anfrage").elements)).text


async def warte(bedingung):
    for _ in range(100):
        if bedingung():
            return
        await asyncio.sleep(0.05)
    raise AssertionError("Zeit abgelaufen")


async def test_vom_ordner_zum_pdf(user: User, material, umgebung, anbieter, monkeypatch):
    geoeffnet = []
    monkeypatch.setattr(gui.typer, "launch", geoeffnet.append)
    (material / "buch").mkdir()
    (material / "buch" / "seite.txt").write_text("Aufgabe 1\nBrüche aus dem Buch addieren.")
    (material / "buch" / "uebung.toml").write_text('fach = "D"')
    gui.richte_ein("k")
    await user.open("/?k=k")
    await user.should_not_see("Lade zuerst unter Einstellungen")

    user.find("Sammlung").click()
    user.find("Ordner oder Datei").type(str(material))
    user.find("Einlesen").click()
    await user.should_see("2 Dateien gelesen, 4 Aufgaben", retries=30)
    await user.should_see("scan.pdf: Kein lesbarer Text")

    user.find("Neues Blatt").click()
    user.find("Passendes suchen").click()
    await user.should_see("Bitte beschreibe kurz")
    user.find("Was soll entstehen?").type("Brüche addieren")
    next(iter(user.find(kind=ui.number, content="Aufgaben").elements)).value = 2
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    assert "Kürze die Brüche" in anfrage(user)
    assert "aus dem Buch" not in anfrage(user)
    # Abwählen wirkt auf die Anfrage.
    user.find(kind=ui.checkbox, content="Aufgabe 2").click()
    await warte(lambda: anfrage(user) and "Kürze die Brüche" not in anfrage(user))
    assert anbieter.gesendet == []

    falsch = aufgabe("Tore")
    falsch["niveaus"]["G"]["items"][1]["l"] = "8"
    anbieter.antworten = [[falsch, aufgabe("Tickets")]]
    user.find("Arbeitsblatt erzeugen").click()
    await user.should_see("Ergebnis stimmt nicht: Aufgabe 1, Niveau G, b)", retries=100)
    assert "aus dem Buch" not in anbieter.gesendet[0]["messages"][1]["content"]
    assert "Kürze" not in anbieter.gesendet[0]["messages"][1]["content"]
    ordner = umgebung / "material" / "Brüche im Stadion"
    vorher = (ordner / "Lösungen.pdf").read_bytes()
    await user.should_see(kind=ui.image, retries=100)
    user.find("Ordner mit PDFs öffnen").click()
    assert geoeffnet == [str(ordner)]

    # Den Fehler von Hand verbessern.
    user.find(marker="bearbeiten-1").click()
    await user.should_see("Aufgabe 1 bearbeiten")
    loesung = next(e for e in user.find(kind=ui.textarea, content="Lösung").elements if e.value == "8")
    loesung.value = " "
    user.find(kind=ui.button, content="Aufgabe speichern").click()
    await user.should_see("dürfen nicht leer sein")
    loesung.value = "7"
    user.find(kind=ui.button, content="Aufgabe speichern").click()
    await user.should_see("PDFs neu gesetzt", retries=100)
    await user.should_not_see("Ergebnis stimmt nicht")
    await user.should_see(kind=ui.image, retries=100)
    assert (ordner / "Lösungen.pdf").read_bytes() != vorher

    # Eine Aufgabe löschen, nach Rückfrage.
    user.find(marker="loeschen-2").click()
    await user.should_see("Aufgabe 2 für alle Niveaus löschen?")
    user.find(kind=ui.button, content="Löschen").click()
    await user.should_not_see("Aufgabe 2: Tickets", retries=100)
    await warte(lambda: "Tickets" not in (ordner / "blatt.json").read_text("utf-8"))


async def test_erster_start(user: User, umgebung, anbieter, monkeypatch):
    gespeichert = {}
    monkeypatch.setattr(gui.ein, "speichere_schluessel", lambda a, s: gespeichert.update({a: s}))
    gui.richte_ein("k")
    await user.open("/?k=k")
    await user.should_see("Lade zuerst unter Einstellungen")
    user.find("Einstellungen").click()
    user.find(kind=ui.input, content="API-Schlüssel").type("sk-neu")
    user.find(kind=ui.button, content="Speichern").click()
    await user.should_see("Gespeichert.")
    assert gespeichert == {"eden": "sk-neu"}


async def test_ohne_schluessel_kein_zugang(user: User):
    gui.richte_ein("geheim")
    await user.open("/?k=falsch")
    await user.should_see("Bitte die App über")
    await user.should_not_see("Einstellungen")


async def test_folien_erzeugen_und_bearbeiten(user: User, material, umgebung, anbieter, monkeypatch):
    geoeffnet = []
    monkeypatch.setattr(gui.typer, "launch", geoeffnet.append)
    gui.richte_ein("k")
    await user.open("/?k=k")
    next(iter(user.find(kind=ui.toggle).elements)).value = "folien"
    await user.should_see("Neue Folien")
    await user.should_see("Titel- und Lösungsfolien kommen dazu")
    user.find("Was soll entstehen?").type("Brüche addieren")
    anzahl = next(iter(user.find(kind=ui.number, content="Folien").elements))
    assert anzahl.value == 8
    anzahl.value = 3
    user.find("Passendes suchen").click()
    await user.should_see("Bitte 4 bis 15 Folien")
    anzahl.value = 4
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    assert "Erstelle genau 4 Folien." in anfrage(user)

    falsch = folie("Jetzt du", "aufgaben")
    falsch["aufgaben"][1]["l"] = "8"
    anbieter.antworten = [[folie("Einstieg", "frage"), folie("So geht es"), falsch, folie("Gut zu wissen", "merke")]]
    user.find("Folien erzeugen").click()
    await user.should_see("Ergebnis stimmt nicht: Folie 4, Niveau G, b)", retries=100)
    # Vier Folien, dazu Titel und Lösungen
    await user.should_see(kind=ui.image, retries=100)
    assert len(user.find(kind=ui.image).elements) == 6
    ordner = umgebung / "material" / "Brüche im Stadion"
    user.find("PowerPoint öffnen").click()
    assert geoeffnet == [str(ordner / "Folien.pptx")]

    user.find(marker="folie-bearbeiten-4").click()
    await user.should_see("Folie 4 bearbeiten")
    next(e for e in user.find(kind=ui.textarea, content="Lösung").elements if e.value == "8").value = "7"
    user.find(kind=ui.button, content="Folie speichern").click()
    await user.should_see("PowerPoint und PDF sind neu", retries=100)
    await user.should_not_see("Ergebnis stimmt nicht")

    # Eine in PowerPoint geänderte Datei bleibt erhalten.
    (ordner / "Folien.pptx").write_bytes(b"von Hand")
    user.find(marker="folie-loeschen-3").click()
    await user.should_see("Folie 3 löschen?")
    user.find(kind=ui.button, content="Löschen").click()
    await user.should_see("Die neue Fassung heißt „Folien (2).pptx“", retries=100)
    assert (ordner / "Folien.pptx").read_bytes() == b"von Hand"
    assert "So geht es" not in json.dumps(json.loads((ordner / "folien.json").read_text("utf-8")), ensure_ascii=False)
    assert len(anbieter.gesendet) == 1

    user.find("Alle Arbeitsblätter").click()
    await user.should_see("Brüche im Stadion")
