"""Folien: Aufteilung auf Seiten, PowerPoint und PDF, und der ganze Weg über die Kommandozeile."""

import io
import json
import zipfile

import pdfplumber
import pytest
from conftest import folie
from lxml import etree
from pptx import Presentation
from test_ablauf import text, uebung

from uebungsblatt import dienst, erzeugen, folien, praesentation, satz
from uebungsblatt.einlesen import lies_text
from uebungsblatt.ki import lies_folien
from uebungsblatt.modelle import Foliensatz

MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
GANZ = [folie("Einstieg", "frage"), folie("So geht es"), folie("Jetzt du", "aufgaben"), folie("Gut zu wissen", "merke")]


def foliensatz(*teile: dict, niveaus: str = "GME") -> Foliensatz:
    alle = lies_folien(json.dumps({"titel": "x", "folien": teile}), list(niveaus), 99)[1]
    return Foliensatz(titel="Brüche", fach="Mathematik", klasse="6", niveaus=list(niveaus), wunsch="", standards=[], folien=alle, erstellt="")


def test_aufteilung():
    s = foliensatz(*GANZ)
    alle = folien.seiten(s)
    assert [p.titel for p in alle] == ["Brüche", "Einstieg", "So geht es", "Jetzt du", "Lösungen: Jetzt du", "Gut zu wissen"]
    assert folien.nummern(s) == [2, 3, 4, 6]
    assert [z.niveau for z in alle[3].spalten] == ["G", "M", "E"]
    assert "7" not in str(alle[3].spalten)
    assert alle[4].spalten[0].zeilen == [r"a) $\frac{1}{2}$", "b) 7"]
    assert alle[4].notiz == ""


@pytest.mark.parametrize("punkte", [["Ein Satz, der etwas länger ist als eine einzige Zeile auf einer solchen Folie."] * 12, ["Wort " * 400], [r"Rechne $\frac{1}{2}+\frac{3}{4}$ aus."] * 15])
def test_langer_text_geht_auf_der_naechsten_folie_weiter(punkte):
    s = foliensatz(folie("Lang", punkte=punkte), folie("Üben", "aufgaben", punkte=punkte))
    alle = folien.seiten(s)
    lang = [p for p in alle if p.titel == "Lang"]
    assert len(lang) > 1
    assert " ".join(z for p in lang for z in p.zeilen).split() == " ".join(punkte).split()
    with pdfplumber.open(io.BytesIO(satz.folien_pdf(s))) as pdf:
        assert len(pdf.pages) == len(alle)
        # Nichts läuft unten hinaus.
        assert all(z["bottom"] < seite.height - 20 for seite in pdf.pages for z in seite.chars)


def test_powerpoint_und_pdf_stimmen_ueberein(tmp_path):
    s = foliensatz(folie("Zeichen", punkte=["#eval *x* & <b>", r"$\unbekannt{1}$"]), *GANZ)
    (tmp_path / "a.pptx").write_bytes(praesentation.schreibe(s))
    p = Presentation(str(tmp_path / "a.pptx"))
    titel = [f.shapes.title.text for f in p.slides]
    with pdfplumber.open(io.BytesIO(satz.folien_pdf(s))) as pdf:
        texte = [seite.extract_text() for seite in pdf.pages]
    assert len(titel) == len(texte)
    assert all(t in x for t, x in zip(titel, texte, strict=True))
    assert "#eval *x* & <b>" in texte[1]
    assert r"$\unbekannt{1}$" in texte[1]
    assert r"$\unbekannt{1}$" in p.slides[1].placeholders[1].text_frame.text
    assert p.slides[2].notes_slide.notes_text_frame.text == "Notiz zu Einstieg"
    assert "Notiz zu" not in "".join(texte)
    # Auch die App selbst kann die Datei samt Formeln wieder einlesen.
    gelesen = lies_text(tmp_path / "a.pptx")
    assert r"Die Hälfte ist $\frac{1}{2}$." in gelesen
    assert r"a) $\frac{1}{4}+\frac{1}{4}=$" in gelesen


def test_formeln_mit_ersatz_fuer_andere_programme():
    with zipfile.ZipFile(io.BytesIO(praesentation.schreibe(foliensatz(*GANZ)))) as z:
        baum = etree.fromstring(z.read("ppt/slides/slide2.xml"))
    huelle = baum.find(f".//{MC}AlternateContent")
    assert huelle.find(f"{MC}Choice").get("Requires") == "a14"
    ersatz = huelle.find(f"{MC}Fallback")
    assert "".join(ersatz.itertext()) == "Die Hälfte ist 1/2."
    assert not list(ersatz.iter("{*}oMath"))
    assert len(list(huelle.iter("{*}oMath"))) == 1


def test_antwort_wird_je_folie_geprueft():
    kaputt = [folie("", "frage"), folie("leer", punkte=[" "]), {"art": "frage"}, "x", folie("ohne E", "aufgaben", "GM"), folie("fremd", "film"), folie("gut")]
    assert [f.titel for f in lies_folien(json.dumps({"titel": "T", "folien": kaputt}), ["G", "M", "E"], 9)[1]] == ["gut"]
    assert lies_folien("[]", ["G"], 9) == ("", [])


def test_vom_wunsch_zur_powerpoint(material, umgebung, anbieter):
    uebung("einlesen", material, "--fach", "M", "--klasse", "6")
    aus = uebung("folien", "Brüche addieren", "-f", "M", "-k", "6", "-a", 4, "--vorschau")
    assert "Erstelle genau 4 Folien." in aus
    assert "Addiere die Brüche" in aus
    assert anbieter.gesendet == []

    anbieter.antworten = [GANZ]
    aus = uebung("folien", "Brüche addieren", "-f", "M", "-k", "6", "-a", 4, "--ja")
    ordner = umgebung / "material" / "Brüche im Stadion"
    assert sorted(p.name for p in ordner.iterdir()) == ["Folien.pdf", "Folien.pptx", "folien.json"]
    assert "Lösungen: Jetzt du" in text(ordner / "Folien.pdf")
    schema = anbieter.gesendet[0]["response_format"]["json_schema"]
    assert (schema["name"], "folien" in schema["schema"]["properties"]) == ("folien", True)
    assert "ohne neue Kosten" in uebung("folien", "Brüche addieren", "-f", "M", "-k", "6", "-a", 4, "--ja")
    assert len(anbieter.gesendet) == 1

    # Neu setzen lässt eine geänderte PowerPoint-Datei stehen, eine unveränderte wird ersetzt.
    assert "Folien.pptx" in uebung("pdf", ordner)
    (ordner / "Folien.pptx").write_bytes(b"von Hand")
    assert "Folien (2).pptx" in uebung("pdf", ordner).replace("\n", "")
    assert (ordner / "Folien.pptx").read_bytes() == b"von Hand"
    uebung("pdf", ordner)
    assert not (ordner / "Folien (3).pptx").exists()


def test_fehlende_folien_werden_einmal_nachgefragt(material, umgebung, anbieter):
    ohne = [folie("A", "frage"), folie("B"), folie("C"), folie("Schluss", "merke")]
    anbieter.antworten = [ohne, [folie("Üben", "aufgaben")]]
    uebung("folien", "Brüche", "-f", "M", "-a", 4, "--ja")
    assert 'der Art "aufgaben"' in anbieter.gesendet[1]["messages"][1]["content"]
    s = erzeugen.lies_folien(umgebung / "material" / "Brüche im Stadion" / "folien.json")
    assert [f.titel for f in s.folien] == ["A", "B", "C", "Üben", "Schluss"]
    anbieter.antworten = [GANZ[:2], ["kaputt"]]
    assert "Folien waren unvollständig" in uebung("folien", "Brüche kürzen", "-f", "M", "-a", 4, "--ja")


def test_grenze_gilt_auch_fuer_folien(material, anbieter):
    uebung("einstellen", "--limit", "0.0001")
    assert "nichts gesendet" in uebung("folien", "Brüche", "-f", "M", "--ja", code=1)
    assert anbieter.gesendet == []


def test_falsches_ergebnis_steht_nicht_auf_der_folie():
    f = folie("Jetzt du", "aufgaben")
    f["aufgaben"][1]["l"] = "8"
    s = foliensatz(f)
    assert folien.falsche_ergebnisse(s) == ["Folie 2, Niveau G, b)"]
    with pdfplumber.open(io.BytesIO(satz.folien_pdf(s))) as pdf:
        assert "stimmt nicht" not in "".join(p.extract_text() for p in pdf.pages)


def test_fehler_beim_setzen_laesst_alles_stehen(tmp_path, monkeypatch):
    s, ordner = foliensatz(*GANZ), tmp_path / "x"
    ordner.mkdir()
    dienst.speichere_folien(ordner, s)
    vorher = {p.name: p.read_bytes() for p in ordner.iterdir()}

    def kaputt(_):
        raise RuntimeError

    monkeypatch.setattr(satz, "folien_pdf", kaputt)
    with pytest.raises(RuntimeError):
        dienst.speichere_folien(ordner, s)
    assert {p.name: p.read_bytes() for p in ordner.iterdir()} == vorher
