"""Eine ganze Stunde aus einem Wunsch."""

from conftest import aufgabe, folie
from typer.testing import CliRunner

from uebungsblatt import cli, erzeugen

lauf = CliRunner()


def folien():
    return [folie("Einstieg", "frage"), folie("Gleichnamig machen"), folie("Üben", "aufgaben")] + [folie(f"Mehr {i}") for i in range(4)] + [folie("Merke", "merke")]


def test_folien_blatt_und_hausaufgabe(material, umgebung, anbieter):
    anbieter.antworten = [folien(), [aufgabe(f"A{i}") for i in range(4)], [aufgabe("H1"), aufgabe("H2")]]
    r = lauf.invoke(cli.app, ["stunde", "Brüche addieren", "--fach", "M", "--ja"])
    assert r.exit_code == 0, r.output
    ordner = sorted(p.name for p in (umgebung / "material").iterdir())
    assert ordner == ["Brüche im Stadion", "Brüche im Stadion – Arbeitsblatt", "Brüche im Stadion – Hausaufgabe"]
    anfragen = [g["messages"][1]["content"] for g in anbieter.gesendet]
    assert "Gleichnamig machen" in anfragen[1] and "A0" in anfragen[2] and "wird nach" not in anfragen[1] + anfragen[2]
    assert erzeugen.lies_blatt(umgebung / "material" / "Brüche im Stadion – Hausaufgabe" / "blatt.json").fassung == "Hausaufgabe"


def test_fehlschlag_behaelt_das_fertige(material, umgebung, anbieter):
    anbieter.antworten = [folien(), 500, [aufgabe("H1"), aufgabe("H2")]]
    r = lauf.invoke(cli.app, ["stunde", "Brüche addieren", "--fach", "M", "--ja"])
    assert r.exit_code == 0, r.output
    assert "Arbeitsblatt ist nicht entstanden" in r.output
    assert len(list((umgebung / "material").iterdir())) == 2


def test_grenze_vor_der_ersten_anfrage(material, anbieter):
    lauf.invoke(cli.app, ["einstellen", "--limit", "0.0001"])
    r = lauf.invoke(cli.app, ["stunde", "Brüche addieren", "--fach", "M", "--ja"])
    assert r.exit_code == 1 and "nichts gesendet" in r.output and not anbieter.gesendet
