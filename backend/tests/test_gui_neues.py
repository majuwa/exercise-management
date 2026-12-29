"""Die neuen Funktionen im Fenster, bedient mit simulierten Klicks."""

import io
import json

from conftest import aufgabe, folie
from nicegui import ui
from nicegui.testing import User
from PIL import Image
from test_gui import anfrage, warte

from uebungsblatt import erzeugen, gui
from uebungsblatt.sammlung import Sammlung


async def test_daraus_machen_und_word(user: User, material, umgebung, anbieter, monkeypatch):
    monkeypatch.setattr(gui.typer, "launch", lambda x: None)
    anbieter.antworten = [[aufgabe(f"T{i}") for i in range(4)]]
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Was soll entstehen?").type("Brüche addieren")
    user.find("Zeichnungen").click()
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    user.find("Arbeitsblatt erzeugen").click()
    await user.should_see("Als Word speichern", retries=100)
    ordner = umgebung / "material" / "Brüche im Stadion"

    user.find("Als Word speichern").click()
    await user.should_see("Gespeichert: G.docx", retries=50)

    item = [{"f": "5 + 1 =", "l": "6"}, {"f": "5 + 2 =", "l": "7"}]
    anbieter.antworten = [json.dumps({"aufgaben": [{"nr": k, "titel": "Neu", "auftrag": "Rechne.", "niveaus": {n: {"zusatz": "", "items": item} for n in "GME"}} for k in range(1, 5)]})]
    user.find("Daraus machen").click()
    user.find(marker="machen-gruppe").click()
    await user.should_see("Neues Blatt aus diesem machen", retries=50)
    user.find(kind=ui.button, content="Senden").click()
    await warte(lambda: erzeugen.lies_blatt(ordner / "blatt.json").gruppe == "A")
    assert (umgebung / "material" / "Brüche im Stadion – Gruppe B" / "G.pdf").is_file()


async def test_ganze_stunde(user: User, material, umgebung, anbieter):
    folien = [folie("Einstieg", "frage"), folie("Üben", "aufgaben")] + [folie(f"Mehr {i}") for i in range(6)]
    anbieter.antworten = [folien, [aufgabe(f"A{i}") for i in range(4)], [aufgabe("H1"), aufgabe("H2")]]
    gui.richte_ein("k")
    await user.open("/?k=k")
    next(iter(user.find(kind=ui.toggle).elements)).value = gui.GANZE_STUNDE
    user.find("Was soll entstehen?").type("Brüche addieren")
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    assert anfrage(user).count("---") == 2
    user.find("Stunde erzeugen").click()
    await warte(lambda: (umgebung / "material" / "Brüche im Stadion – Hausaufgabe" / "G.pdf").is_file())


async def test_bild_beschreiben_und_einfuegen(user: User, material, umgebung, anbieter):
    aus = io.BytesIO()
    Image.new("RGB", (200, 100), "red").save(aus, "PNG")
    from docx import Document

    d = Document()
    d.add_paragraph("Aufgabe 1")
    d.add_paragraph("Bruchteile von Brüchen addieren")
    d.add_picture(io.BytesIO(aus.getvalue()))
    d.save(material / "bild.docx")
    erzeugen.sammlung(gui.ein.lade()).einlesen([material / "bild.docx"], "M", None)
    anbieter.antworten = [[aufgabe("Tore") | {"bild": "B1"}, *(aufgabe(f"T{i}") for i in range(3))]]
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Was soll entstehen?").type("Brüche addieren")
    user.find("Passendes suchen").click()
    await user.should_see("Bild beschreiben", retries=30)
    user.find("Bild beschreiben").type("Rotes Rechteck")
    await warte(lambda: "B1: Rotes Rechteck" in anfrage(user))
    user.find("Arbeitsblatt erzeugen").click()
    await user.should_see("Als Word speichern", retries=100)
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert erzeugen.lies_blatt(ordner / "blatt.json").aufgaben[0].bild
    user.find(marker="bearbeiten-1").click()
    await user.should_see("Eigenes Bild wählen")
    user.find(kind=ui.button, content="Entfernen").click()
    user.find(kind=ui.button, content="Aufgabe speichern").click()
    await warte(lambda: not erzeugen.lies_blatt(ordner / "blatt.json").aufgaben[0].bild)


async def test_erkannten_text_pruefen(user: User, material, umgebung):
    s: Sammlung = erzeugen.sammlung(gui.ein.lade())
    s.einlesen([material / "brueche.txt"], "M", None)
    s._db().execute("update aufgabe set ungeprueft = 1").connection.commit()
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Sammlung").click()
    tabelle = next(iter(user.find(kind=ui.table).elements))
    nummer = tabelle.rows[0]["id"]
    assert tabelle.rows[0]["stand"] == "bitte prüfen"
    user.find(kind=ui.table).trigger("rowClick", [None, {"id": nummer}, 0])
    await user.should_see("Dieser Text wurde erkannt")
    user.find(marker="aufgabentext").clear().type("Aufgabe 1\nAddiere 1/3 und 1/6")
    user.find("Text speichern").click()
    await warte(lambda: not next(t for t in erzeugen.sammlung(gui.ein.lade()).alle() if t.id == nummer).ungeprueft)
