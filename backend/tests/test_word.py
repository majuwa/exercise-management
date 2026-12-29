"""Word-Dateien."""

import docx
from conftest import pruefaufgabe
from typer.testing import CliRunner

from uebungsblatt import cli, erzeugen, satz

lauf = CliRunner()


def text(datei) -> str:
    d = docx.Document(str(datei))
    return "\n".join([*(p.text for p in d.paragraphs), *(c.text for t in d.tables for r in t.rows for c in r.cells)])


def test_klassenarbeit_als_word(material, umgebung, anbieter, tmp_path):
    a = pruefaufgabe("Brüche")
    a["niveaus"]["G"]["figur"] = {"art": "bruch", "werte": [1, 4], "namen": []}
    anbieter.antworten = [[a]]
    assert lauf.invoke(cli.app, ["klassenarbeit", "Brüche", "--fach", "M", "-a", "1", "--ja"]).exit_code == 0
    ordner = umgebung / "material" / "Klassenarbeit Brüche im Stadion"
    r = lauf.invoke(cli.app, ["word", str(ordner)])
    assert r.exit_code == 0, r.output

    g = docx.Document(str(ordner / "G.docx"))
    assert "Klassenarbeit: Brüche im Stadion" in text(ordner / "G.docx") and "___ / 3 Punkte" in text(ordner / "G.docx")
    assert "Ansatz" not in text(ordner / "G.docx")
    assert g.element.body.xpath(".//m:oMath")
    assert len(g.inline_shapes) == 1
    assert "Notenschlüssel" in text(ordner / "Lösungen.docx") and "Ansatz 1" in text(ordner / "Lösungen.docx")

    # Unverändertes wird ersetzt, von der Lehrkraft Geändertes bleibt.
    assert lauf.invoke(cli.app, ["word", str(ordner)]).exit_code == 0
    assert not (ordner / "G (2).docx").exists()
    g = docx.Document(str(ordner / "G.docx"))
    g.add_paragraph("von Hand ergänzt")
    g.save(ordner / "G.docx")
    assert lauf.invoke(cli.app, ["word", str(ordner)]).exit_code == 0
    assert "von Hand ergänzt" in text(ordner / "G.docx") and (ordner / "G (2).docx").is_file()
    assert satz.zeichnung_png({"art": "kreis", "werte": [2], "namen": []}).startswith(b"\x89PNG")
    assert erzeugen.lies_blatt(ordner / "blatt.json")
