"""Zweite Fassung, Übungsblatt und einfache Sprache aus einem fertigen Blatt."""

import json

import pdfplumber
import pytest
from conftest import aufgabe, pruefaufgabe
from typer.testing import CliRunner

from uebungsblatt import cli, erzeugen

lauf = CliRunner()


def neu(nr: int, zahl: int = 5, teile: int = 2) -> dict:
    items = [{"f": f"{zahl} + {k} =", "l": f"{zahl + k}", "b": "Ergebnis"} for k in range(teile)]
    return {"nr": nr, "titel": f"Neu {nr}", "auftrag": "Berechne.", "niveaus": {n: {"zusatz": "", "items": items} for n in "GME"}}


def seite(datei) -> str:
    with pdfplumber.open(datei) as pdf:
        return "\n".join(s.extract_text() for s in pdf.pages)


@pytest.fixture
def arbeit(material, umgebung, anbieter):
    anbieter.antworten = [[pruefaufgabe("Erstens"), pruefaufgabe("Zweitens")]]
    r = lauf.invoke(cli.app, ["klassenarbeit", "Brüche", "--fach", "M", "-a", "2", "--ja"])
    assert r.exit_code == 0, r.output
    anbieter.gesendet.clear()
    return umgebung / "material" / "Klassenarbeit Brüche im Stadion"


def test_gruppe_b(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"aufgaben": [neu(2), neu(1)]})]
    r = lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"])
    assert r.exit_code == 0, r.output
    b_ordner = arbeit.parent / "Klassenarbeit Brüche im Stadion – Gruppe B"
    a, b = erzeugen.lies_blatt(arbeit / "blatt.json"), erzeugen.lies_blatt(b_ordner / "blatt.json")
    assert (a.gruppe, b.gruppe, a.vergeben) == ("A", "B", ["B"])
    assert [x.titel for x in b.aufgaben] == ["Neu 1", "Neu 2"]
    assert [i.p for i in b.aufgaben[0].niveaus["G"].items] == [2, 1]
    assert "Gruppe A" in seite(arbeit / "G.pdf") and "Gruppe B" in seite(b_ordner / "G.pdf")
    assert "Lösung" not in anbieter.gesendet[0]["messages"][1]["content"]

    r = lauf.invoke(cli.app, ["variante", str(b_ordner), "--ja"])
    assert r.exit_code == 1 and "Gruppe A" in r.output


def test_fehlende_aufgabe_wird_einzeln_nachgefragt_und_gemerkt(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"aufgaben": [neu(1), neu(2, teile=3)]}), json.dumps({"aufgaben": []})]
    r = lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"])
    assert r.exit_code == 1 and "gemerkt" in r.output
    assert "Aufgabe 2" in anbieter.gesendet[1]["messages"][1]["content"] and "Aufgabe 1:" not in anbieter.gesendet[1]["messages"][1]["content"]
    assert len(list(arbeit.parent.iterdir())) == 1
    assert erzeugen.lies_blatt(arbeit / "blatt.json").gruppe == ""

    anbieter.gesendet.clear()
    anbieter.antworten = [json.dumps({"aufgaben": [neu(2)]})]
    assert lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"]).exit_code == 0
    assert "Aufgabe 1:" not in anbieter.gesendet[0]["messages"][1]["content"]


def test_nachschrieb(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"aufgaben": [neu(1), neu(2)]})]
    assert lauf.invoke(cli.app, ["variante", str(arbeit), "--nachschrieb", "--ja"]).exit_code == 0
    assert (arbeit.parent / "Klassenarbeit Brüche im Stadion – Nachschreibarbeit" / "Lösungen.pdf").is_file()


def test_uebungsblatt_mit_checkliste(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"titel": "x", "aufgaben": [aufgabe("Üben 1"), aufgabe("Üben 2")], "checkliste": ["Ich kann Brüche addieren."]})]
    r = lauf.invoke(cli.app, ["ueben", str(arbeit), "--ja"])
    assert r.exit_code == 0, r.output
    assert "wortgleich" in r.output
    ordner = arbeit.parent / "Brüche im Stadion – Übung"
    text = seite(ordner / "G.pdf")
    assert "Ich kann Brüche addieren." in text and "noch üben" in text and "Punkt" not in text
    assert "Ich kann" not in seite(ordner / "Lösungen.pdf")


def test_einfache_sprache_behaelt_zahlen_und_loesungen(arbeit, anbieter):
    def einfach(nr, frage):
        return {"nr": nr, "titel": "Leicht", "auftrag": "Rechne.", "niveaus": {n: {"zusatz": "", "items": [{"f": r"$\frac{1}{4}+\frac{1}{4}=$ ___"}, {"f": frage}]} for n in "GME"}}

    anbieter.antworten = [json.dumps({"aufgaben": [einfach(1, "3 + 4 ="), einfach(2, "3 + 5 =")], "woerter": [{"wort": "addieren", "erklaerung": "zusammen rechnen"}]})]
    r = lauf.invoke(cli.app, ["sprache", str(arbeit), "--ja"])
    assert r.exit_code == 0, r.output
    b = erzeugen.lies_blatt(arbeit.parent / "Klassenarbeit Brüche im Stadion – einfache Sprache" / "blatt.json")
    assert b.aufgaben[1].niveaus["G"].items[1].f == "3 + 4 =" and "alte Wortlaut" in r.output
    assert b.aufgaben[0].niveaus["G"].items[1].l == "7" and b.aufgaben[0].auftrag == "Rechne."
    assert b.woerter[0].wort == "addieren"


def test_nur_wortliste(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"woerter": [{"wort": "Bruch", "erklaerung": "ein Teil vom Ganzen"}]})]
    r = lauf.invoke(cli.app, ["sprache", str(arbeit), "--nicht-einfach", "--ja"])
    assert r.exit_code == 0, r.output
    assert "aufgaben" not in anbieter.gesendet[0]["response_format"]["json_schema"]["schema"]["properties"]
    assert "ein Teil vom Ganzen" in seite(arbeit.parent / "Klassenarbeit Brüche im Stadion – Wortliste" / "G.pdf")


def test_gemerktes_gilt_nicht_mehr_nach_einer_verbesserung(arbeit, anbieter):
    anbieter.antworten = [json.dumps({"aufgaben": [neu(1)]}), json.dumps({"aufgaben": []})]
    assert lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"]).exit_code == 1
    b = json.loads((arbeit / "blatt.json").read_text("utf-8"))
    b["aufgaben"][0]["niveaus"]["G"]["items"][0]["l"] = "verbessert"
    (arbeit / "blatt.json").write_text(json.dumps(b), "utf-8")
    anbieter.gesendet.clear()
    anbieter.antworten = [json.dumps({"aufgaben": [neu(1), neu(2)]})]
    assert lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"]).exit_code == 0
    assert "Aufgabe 1:" in anbieter.gesendet[0]["messages"][1]["content"]


def test_fehlende_wortliste_wirft_nichts_weg(arbeit, anbieter):
    def gleich(nr):
        return {"nr": nr, "titel": "T", "auftrag": "", "niveaus": {n: {"zusatz": "", "items": [{"f": r"$\frac{1}{4}+\frac{1}{4}=$ ___"}, {"f": "3 + 4 ="}]} for n in "GME"}}

    anbieter.antworten = [json.dumps({"aufgaben": [gleich(1), gleich(2)], "woerter": []})]
    r = lauf.invoke(cli.app, ["sprache", str(arbeit), "--ja"])
    assert r.exit_code == 0 and "keine Wortliste" in r.output
    b = erzeugen.lies_blatt(arbeit.parent / "Klassenarbeit Brüche im Stadion – einfache Sprache" / "blatt.json")
    # Eine verschwundene Arbeitsanweisung wird wiederhergestellt.
    assert b.aufgaben[0].auftrag == "Berechne."


def test_fehlendes_layout_kostet_nichts(arbeit, anbieter):
    e = cli.ein.lade()
    e.layout = "weg"
    cli.ein.speichere(e)
    r = lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"])
    assert r.exit_code == 1 and not anbieter.gesendet


def test_formel_mit_nur_einem_strich(arbeit, anbieter):
    a = neu(1)
    a["niveaus"]["G"]["items"][0]["f"] = "$\x0crac{1}{3}$ ist"
    anbieter.antworten = [json.dumps({"aufgaben": [a, neu(2)]})]
    assert lauf.invoke(cli.app, ["variante", str(arbeit), "--ja"]).exit_code == 0
    ordner = arbeit.parent / "Klassenarbeit Brüche im Stadion – Gruppe B"
    assert erzeugen.lies_blatt(ordner / "blatt.json").aufgaben[0].niveaus["G"].items[0].f == r"$\frac{1}{3}$ ist"
    assert lauf.invoke(cli.app, ["word", str(ordner)]).exit_code == 0
