"""KI-Prüfung: Befunde lesen, übernehmen und verwerfen, und der ganze Weg über Kommandozeile und Fenster."""

import json

import pytest
from conftest import aufgabe, befund, folie, urteil
from nicegui import ui
from nicegui.testing import User
from test_ablauf import text, uebung

from uebungsblatt import einstellungen as ein
from uebungsblatt import erzeugen, gui, pruefung
from uebungsblatt.ki import lies_antwort, lies_folien
from uebungsblatt.modelle import Blatt, Foliensatz, Pruefung

ANGABEN = {"titel": "Brüche", "fach": "Mathematik", "klasse": "6", "niveaus": ["G", "M"], "wunsch": "Brüche", "standards": [], "erstellt": ""}
FALSCH = aufgabe("Tore")
FALSCH["niveaus"]["G"]["items"][1]["l"] = "8"


def blatt(*teile: dict) -> Blatt:
    return Blatt(**ANGABEN, aufgaben=lies_antwort(json.dumps({"aufgaben": teile}), ["G", "M"], 9)[1])


def folien(*teile: dict) -> Foliensatz:
    return Foliensatz(**ANGABEN, folien=lies_folien(json.dumps({"folien": teile}), ["G", "M"], 9)[1])


def geprueft(werk, *befunde: dict):
    werk.pruefung = Pruefung(befunde=pruefung.lies_befunde(urteil(*befunde), werk), stand=pruefung.stand(werk))
    return werk


def test_loesungen_stehen_nach_allen_aufgaben():
    a = pruefung.schreibe_anfrage(blatt(FALSCH, aufgabe("Tickets")))
    vorn, hinten = a.split("Lösungen:")
    assert "Aufgabe 2: Tickets" in vorn
    assert "[G] (2) 3 + 4 =" in vorn
    assert "[G] (2) 8" not in vorn
    assert "[G] (2) 8" in hinten
    f = pruefung.schreibe_anfrage(folien(folie("Einstieg"), folie("Jetzt du", "aufgaben")))
    assert "notiz: Notiz zu Einstieg" in f
    assert "Folie 2\n[G] (1)" in f.split("Lösungen:")[1]


def test_befunde_werden_einzeln_geprueft():
    w = blatt(FALSCH, aufgabe("Tickets"))
    b = pruefung.lies_befunde(urteil(
        befund(1, "loesung", "7", "G", 2), befund(1, "loesung", "9", "G", 2), befund(9, "titel", "x"), befund(2, "frage", "x", "E", 1), befund(2, "loesung", "x", "G", 7),
        befund(1, "punkt", "x"), befund(1, "titel", "Tore"), befund(1, problem=" "), "x"), w)
    assert [(x.nr, x.feld, x.teil, x.neu) for x in b] == [
        (1, "loesung", 2, "7"), (1, "loesung", 2, ""), (0, "sonst", 0, ""), (2, "sonst", 0, ""), (2, "sonst", 0, ""), (1, "sonst", 0, ""), (1, "titel", 0, "")]
    assert b[0].alt == "8"
    assert pruefung.ort(w, b[0]) == "Aufgabe 1, Niveau G, b), Lösung"


@pytest.mark.parametrize(("roh", "ergebnis"), [("kein JSON", None), ("{}", None), ('{"befunde": "keine"}', None), ('{"befunde": ["x"]}', None), ('{"befunde": []}', [])])
def test_unlesbar_ist_nicht_fehlerfrei(roh, ergebnis):
    assert pruefung.lies_befunde(roh, blatt(FALSCH)) == ergebnis


def test_uebernehmen_und_ueberholte_befunde():
    w = geprueft(blatt(FALSCH, aufgabe("Tickets")), befund(1, "loesung", "7", "G", 2), befund(2, "titel", "Karten"), befund(1))
    neu = pruefung.uebernimm(w, w.pruefung.befunde[0])
    assert (w.aufgaben[0].niveaus["G"].items[1].l, neu.aufgaben[0].niveaus["G"].items[1].l) == ("8", "7")
    assert [b.feld for b in pruefung.offene(neu)] == ["titel", "sonst"]
    assert not pruefung.geaendert(neu)
    # Von Hand geändert: Der Befund passt nicht mehr und verschwindet.
    neu.aufgaben[1].titel = "Eintritt"
    assert [b.feld for b in pruefung.offene(neu)] == ["sonst"]
    assert pruefung.geaendert(neu)
    # Nach dem Löschen der ersten Aufgabe zeigt der Befund weiter auf dieselbe Aufgabe.
    ohne = pruefung.ohne_teil(w, 0)
    assert pruefung.uebernimm(ohne, pruefung.offene(ohne)[0]).aufgaben[0].titel == "Karten"
    assert len(ohne.pruefung.befunde) == 1


def test_befunde_auf_folien():
    w = geprueft(folien(folie("Einstieg", "frage"), folie("Jetzt du", "aufgaben"), folie("Schluss", "merke")), befund(3, "punkt", "Besser", teil=1), befund(2, "loesung", "5", "G", 2))
    # Die dritte Folie ist wegen Titel- und Lösungsfolie die fünfte Seite.
    assert [pruefung.ort(w, b) for b in w.pruefung.befunde] == ["Folie 5, Text", "Folie 3, Niveau G, b), Lösung"]
    assert pruefung.uebernimm(w, w.pruefung.befunde[0]).folien[2].punkte == ["Besser"]
    assert w.pruefung.befunde[1].neu == ""


def test_beschreibung_aus_den_einstellungen():
    e = ein.Einstellungen(pruefung_loesungen="Nur Einheiten.")
    for werk, andere in ((blatt(FALSCH), "Folien:"), (folien(folie("A")), "Arbeitsblatt:")):
        regeln = pruefung.pruefart(e, werk).regeln
        assert "Nur Einheiten." in regeln
        assert andere not in regeln
        assert pruefung.BESCHREIBUNG_LOESUNGEN not in regeln


def test_kommandozeile(material, umgebung, anbieter):
    anbieter.antworten = [[FALSCH], urteil(befund(1, "loesung", "7", "G", 2, "Falsch addiert."))]
    aus = uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja", "--pruefen")
    assert "Prüfung: etwa" in aus
    assert "Aufgabe 1, Niveau G, b), Lösung: Falsch addiert." in aus
    assert "Vorschlag: 7" in aus
    assert "2 Anfragen" in uebung("einstellen")
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert erzeugen.lies_werk(ordner).pruefung.befunde[0].alt == "8"
    # Die Datei mit den Lösungen ist unverändert, bis die Lehrkraft entscheidet.
    assert "8" in text(ordner / "Lösungen.pdf")

    # Dasselbe Blatt noch einmal kostet auch mit Prüfung nichts.
    assert "ohne neue Kosten" in uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja", "--pruefen")
    assert len(anbieter.gesendet) == 2

    assert "Lösungen:" in uebung("pruefen", ordner, "--vorschau")
    assert len(anbieter.gesendet) == 2
    anbieter.antworten = [urteil()]
    assert "Keine offenen Hinweise" in uebung("pruefen", ordner, "--ja")
    assert erzeugen.lies_werk(ordner).pruefung.befunde == []


def test_folien_ueber_die_kommandozeile(material, umgebung, anbieter):
    anbieter.antworten = [[folie("A", "frage"), folie("B"), folie("Üben", "aufgaben"), folie("C", "merke")], urteil(befund(2, "titel", "Besser"))]
    uebung("einstellen", "--pruefen")
    assert "Folie 3, Titel" in uebung("folien", "Brüche", "-f", "M", "-a", 4, "--ja")
    s = erzeugen.lies_werk(umgebung / "material" / "Brüche im Stadion")
    assert s.pruefung.befunde[0].neu == "Besser"
    assert s.pptx_summe
    uebung("einstellen", "--nicht-pruefen")
    assert not ein.lade().pruefen


@pytest.mark.parametrize("antwort", ["kein JSON", 429])
def test_misslungene_pruefung_laesst_das_blatt_stehen(material, umgebung, anbieter, antwort):
    anbieter.antworten = [[FALSCH], antwort]
    assert "KI-Prüfung ist nicht gelungen" in uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja", "--pruefen")
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert (ordner / "Lösungen.pdf").is_file()
    assert erzeugen.lies_werk(ordner).pruefung is None


def test_grenze_gilt_auch_fuer_die_pruefung(material, umgebung, anbieter):
    anbieter.antworten = [[FALSCH]]
    uebung("neu", "Brüche", "-f", "M", "-a", 1, "--ja")
    uebung("einstellen", "--limit", "0.0003")
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert "nichts gesendet" in uebung("pruefen", ordner, "--ja", code=1)
    assert len(anbieter.gesendet) == 1


async def test_im_fenster(user: User, material, umgebung, anbieter):
    gui.richte_ein("k")
    await user.open("/?k=k")
    user.find("Einstellungen").click()
    feld = next(iter(user.find(marker="pruefung_blatt").elements))
    assert feld.value == pruefung.BESCHREIBUNG_BLATT
    feld.value = "Achte auf Fußball."
    user.find("Beschreibungen speichern").click()
    assert (ein.lade().pruefung_blatt, ein.lade().pruefung_folien) == ("Achte auf Fußball.", "")

    user.find("Neues Blatt").click()
    user.find("Was soll entstehen?").type("Brüche addieren")
    next(iter(user.find(kind=ui.number, content="Aufgaben").elements)).value = 1
    user.find("Passendes suchen").click()
    await user.should_see("Etwa ", retries=30)
    await user.should_not_see("Prüfung: etwa")
    user.find(kind=ui.checkbox, content="Danach von der KI prüfen lassen").click()
    assert ein.lade().pruefen
    await user.should_see("Prüfung: etwa")
    anbieter.antworten = [[FALSCH], urteil(befund(1, "loesung", "7", "G", 2, problem="Falsch addiert."), befund(1, problem="Zu leicht."))]
    user.find("Arbeitsblatt erzeugen").click()
    await user.should_see("Falsch addiert.", retries=100)
    assert "Achte auf Fußball." in anbieter.gesendet[1]["messages"][0]["content"]
    ordner = umgebung / "material" / "Brüche im Stadion"
    vorher = (ordner / "Lösungen.pdf").read_bytes()

    user.find(marker="uebernehmen-1").click()
    await user.should_see("PDFs neu gesetzt", retries=100)
    await user.should_not_see("Falsch addiert.")
    await user.should_not_see("Ergebnis stimmt nicht")
    assert (ordner / "Lösungen.pdf").read_bytes() != vorher
    user.find(marker="verwerfen-1").click()
    await user.should_see("Keine offenen Hinweise", retries=100)
    assert len(anbieter.gesendet) == 2

    anbieter.antworten = [urteil(befund(1, "titel", "Treffer", problem="Besserer Titel."))]
    user.find("Noch einmal prüfen").click()
    await user.should_see("Prüfung starten", retries=100)
    assert len(anbieter.gesendet) == 2
    user.find("Prüfung starten").click()
    await user.should_see("Besserer Titel.", retries=100)

    user.find("Einstellungen").click()
    user.find("Mitgelieferte wiederherstellen").click()
    assert ein.lade().pruefung_blatt == ""
