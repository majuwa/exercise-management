"""Klassenarbeiten: Punkte, Notenschlüssel, Layout, und der ganze Weg über Kommandozeile und Fenster."""

import json

import pytest
from conftest import aufgabe, pruefaufgabe, urteil
from nicegui import ui
from nicegui.testing import User
from test_ablauf import text, uebung
from test_gui import anfrage, warte

from uebungsblatt import arbeit, erzeugen, gui, pruefung
from uebungsblatt import einstellungen as ein
from uebungsblatt.ki import lies_arbeit
from uebungsblatt.modelle import Fehler

ZWEI = [pruefaufgabe("Tore"), pruefaufgabe("Tickets")]
BEFEHL = ("klassenarbeit", "Brüche addieren", "-f", "M", "-k", "6", "-a", 2)


def test_notenschluessel():
    assert arbeit.lies_schluessel("90, 70;50 30 % 10") == [90, 70, 50, 30, 10]
    assert arbeit.lies_schluessel(" ") == []
    # Aufgerundet auf halbe Punkte: 90 % von 23 sind 20,7.
    assert arbeit.notengrenzen([90, 70, 50, 30, 10], 23) == [21, 16.5, 11.5, 7, 2.5]
    assert arbeit.notengrenzen([90, 70, 50, 30, 10], 20) == [18, 14, 10, 6, 2]


@pytest.mark.parametrize("falsch", ["90, 70, 50, 30", "90, 70, 70, 30, 10", "10, 30, 50, 70, 90", "101, 70, 50, 30, 10", "90, 70, 50, 30, 0", "90, 70, 50, 30, zehn", "-90, 70, 50, 30, 10"])
def test_falscher_notenschluessel(falsch):
    with pytest.raises(Fehler, match="fünf fallende"):
        arbeit.lies_schluessel(falsch)


def test_aufgaben_ohne_punkte_zaehlen_nicht():
    null = pruefaufgabe("Null")
    null["niveaus"]["E"]["items"][0]["p"] = 0
    titel, aufgaben = lies_arbeit(json.dumps({"titel": "Klassenarbeit: Brüche", "aufgaben": [aufgabe("Ohne"), null, pruefaufgabe("Gut")]}), ["G", "M", "E"], 9)
    assert (titel, [a.titel for a in aufgaben]) == ("Brüche", ["Gut"])


def test_vom_wunsch_zur_klassenarbeit(material, umgebung, anbieter):
    aus = uebung(*BEFEHL, "--zeit", 60, "--hilfsmittel", "Taschenrechner", "--vorschau")
    assert "Arbeitszeit: 60 Minuten. Hilfsmittel: Taschenrechner." in aus
    assert anbieter.gesendet == []

    anbieter.antworten = [ZWEI]
    aus = uebung(*BEFEHL, "--ja")
    assert "45 Minuten. Punkte: G 6 · M 6 · E 6" in aus
    format_ = anbieter.gesendet[0]["response_format"]["json_schema"]
    assert format_["name"] == "klassenarbeit"
    assert "Hilfsmittel: keine." in anbieter.gesendet[0]["messages"][1]["content"]
    ordner = umgebung / "material" / "Klassenarbeit Brüche im Stadion"
    assert sorted(p.name for p in ordner.iterdir()) == ["E.pdf", "G.pdf", "Lösungen.pdf", "M.pdf", "blatt.json"]
    blatt, loesungen = text(ordner / "G.pdf"), text(ordner / "Lösungen.pdf")
    for t in ("Klassenarbeit: Brüche im Stadion", "Arbeitszeit: 45 Minuten", "Hilfsmittel: keine", "von 6", "Note:", "/ 3 Punkte", "(2 P.)", "(1 P.)"):
        assert t in blatt
    assert "Ansatz" not in blatt
    assert "Notenschlüssel" not in blatt
    for t in ("Notenschlüssel (6 Punkte)", "5,5 4,5 3 2 1 darunter", "(2 P.: Ansatz 1, Ergebnis 1)"):
        assert t in loesungen

    # Gleiche Anfrage, inzwischen ohne Noten: aus dem Speicher, aber mit dem neuen Schlüssel.
    assert "Noten:    keine" in uebung("einstellen", "--notenschluessel", "")
    assert "ohne neue Kosten" in uebung(*BEFEHL, "--ja")
    ordner = umgebung / "material" / "Klassenarbeit Brüche im Stadion (2)"
    assert "Note:" not in text(ordner / "M.pdf")
    assert "Insgesamt 6 Punkte" in text(ordner / "Lösungen.pdf")
    assert "Notenschlüssel" not in text(ordner / "Lösungen.pdf")
    assert "fünf fallende" in uebung("einstellen", "--notenschluessel", "90", code=1)


def test_nachfrage_bleibt_eine_klassenarbeit(material, umgebung, anbieter):
    anbieter.antworten = [[ZWEI[0], aufgabe("Ohne Punkte")], [ZWEI[1]]]
    uebung(*BEFEHL, "--ja")
    zweite = anbieter.gesendet[1]["messages"][1]["content"]
    assert "Arbeitszeit: 45 Minuten." in zweite
    assert "Schon vorhanden, nicht wiederholen: Tore" in zweite
    assert "Erstelle genau 1 Aufgabe." in zweite


def test_eigenes_layout_verliert_keine_punkte(material, umgebung, anbieter):
    uebung("layout", "neu", "schule")
    layout = umgebung / "layouts" / "schule" / "layout.typ"
    eigenes = layout.read_text("utf-8").replace("[Name:", "[Musterschule, Name:")
    layout.write_text(eigenes, "utf-8")
    anbieter.antworten = [ZWEI]
    uebung(*BEFEHL, "--ja", "--layout", "schule")
    pdf = umgebung / "material" / "Klassenarbeit Brüche im Stadion" / "G.pdf"
    assert "Musterschule" in text(pdf)
    assert "von 6" in text(pdf)
    # Eine ältere Kopie, die Klassenarbeiten nicht kennt
    layout.write_text(eigenes.replace("#let arbeit = daten.arbeit", "#let arbeit = none"), "utf-8")
    uebung("pdf", pdf.parent, "--layout", "schule")
    assert "Musterschule" not in text(pdf)
    assert "von 6" in text(pdf)


def test_pruefung_sieht_punkte_und_arbeitszeit(material, umgebung, anbieter):
    anbieter.antworten = [ZWEI, urteil()]
    uebung(*BEFEHL, "--ja", "--pruefen")
    regeln, gefragt = (m["content"] for m in anbieter.gesendet[1]["messages"])
    assert pruefung.BESCHREIBUNG_ARBEIT in regeln
    assert pruefung.BESCHREIBUNG_BLATT not in regeln
    assert "Arbeitszeit: 45 Minuten" in gefragt
    assert "[G] (1) 2: Ansatz 1, Ergebnis 1\n[G] (2) 1\n" in gefragt.split("Punkte:")[1]
    werk = erzeugen.lies_blatt(umgebung / "material" / "Klassenarbeit Brüche im Stadion" / "blatt.json")
    assert not pruefung.geaendert(werk)
    werk.aufgaben[0].niveaus["G"].items[0].p = 5
    assert pruefung.geaendert(werk)


async def test_klassenarbeit_im_fenster(user: User, material, umgebung, anbieter):
    gui.richte_ein("k")
    await user.open("/?k=k")
    await user.should_not_see("Arbeitszeit in Minuten")
    next(iter(user.find(kind=ui.toggle).elements)).value = "klassenarbeit"
    await user.should_see("Neue Klassenarbeit")
    user.find("Was soll entstehen?").type("Brüche addieren")
    next(iter(user.find(kind=ui.number, content="Aufgaben").elements)).value = 2
    minuten = next(iter(user.find(kind=ui.number, content="Arbeitszeit in Minuten").elements))
    minuten.value = 5
    user.find("Passendes suchen").click()
    await user.should_see("Bitte eine Arbeitszeit von 10 bis 240")
    minuten.value = 30
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    assert "Arbeitszeit: 30 Minuten. Hilfsmittel: keine." in anfrage(user)

    anbieter.antworten = [ZWEI]
    user.find("Klassenarbeit erzeugen").click()
    await user.should_see("30 Minuten. Punkte: G 6 · M 6 · E 6", retries=100)
    ordner = umgebung / "material" / "Klassenarbeit Brüche im Stadion"

    # Punkte einer Teilaufgabe ändern
    user.find(marker="bearbeiten-1").click()
    await user.should_see("Aufgabe 1 bearbeiten")
    # Das erste Feld gehört zu Niveau G.
    feld = min((e for e in user.find(kind=ui.number, content="Punkte").elements if e.value == 2), key=lambda e: e.id)
    feld.value = None
    user.find(kind=ui.button, content="Aufgabe speichern").click()
    await user.should_see("mindestens einen Punkt")
    feld.value = 4
    user.find(kind=ui.button, content="Aufgabe speichern").click()
    await user.should_see("Punkte: G 8 · M 6 · E 6", retries=100)

    user.find("Angaben ändern").click()
    await user.should_see("Angaben speichern")
    noten = next(e for e in user.find(kind=ui.input, content="Notenschlüssel").elements if e.props["label"] == "Notenschlüssel")
    noten.value = "1, 2"
    user.find("Angaben speichern").click()
    await user.should_see("fünf fallende")
    noten.value = ""
    user.find("Angaben speichern").click()
    await warte(lambda: json.loads((ordner / "blatt.json").read_text("utf-8"))["arbeit"]["schluessel"] == [])
    assert len(anbieter.gesendet) == 1

    user.find("Alle Arbeitsblätter").click()
    await user.should_see("Klassenarbeit Brüche im Stadion")


async def test_schluessel_und_beschreibung_in_den_einstellungen(user: User, umgebung, anbieter):
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Einstellungen").click()
    feld = next(iter(user.find(kind=ui.input, content="Notenschlüssel für neue").elements))
    feld.value = "falsch"
    user.find(kind=ui.button, content="Speichern").click()
    await user.should_see("fünf fallende")
    feld.value = "92, 75, 60, 45, 20"
    user.find(kind=ui.button, content="Speichern").click()
    await user.should_see("Gespeichert.")
    next(iter(user.find(marker="pruefung_arbeit").elements)).value = "Achte auf die Zeit."
    user.find("Beschreibungen speichern").click()
    await warte(lambda: ein.lade().pruefung_arbeit == "Achte auf die Zeit.")
    assert ein.lade().notenschluessel == [92, 75, 60, 45, 20]
