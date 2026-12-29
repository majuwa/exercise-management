import json
import shutil
from pathlib import Path

import httpx
import pytest

from uebungsblatt import bildungsplan as bp
from uebungsblatt import cli, dienst, ki, ocr, texte

FIXTURES = Path(__file__).parent / "fixtures"

MODELLE = {"data": [{
    "id": "mistral-5-flash", "mode": "chat", "regions": [{"code": "eu"}], "capabilities": {"supports_response_schema": True, "supports_reasoning": True},
    "reasoning": {"supported_efforts": ["high", "low"]}, "pricing": {"input_cost_per_token": 7e-8, "output_cost_per_token": 2e-7},
    "endpoints": [{"regions": [{"code": "eu"}], "pricing": {"input_cost_per_token": 9e-8, "output_cost_per_token": 2.6e-7}}],
}, {"id": "nur-usa", "mode": "chat", "regions": [{"code": "us"}], "capabilities": {"supports_response_schema": True}}]}


def aufgabe(titel: str, niveaus: str = "GME") -> dict:
    return {"titel": titel, "auftrag": "Berechne.", "zeilen": 0, "niveaus": {
        n: {"zusatz": "", "items": [{"f": r"$\frac{1}{4}+\frac{1}{4}=$ ___", "l": r"$\frac{1}{2}$"}, {"f": "3 + 4 =", "l": "7"}]} for n in niveaus}}


def pruefaufgabe(titel: str, niveaus: str = "GME") -> dict:
    """Aufgabe einer Klassenarbeit: a) 2 Punkte, b) 1 Punkt."""
    a = aufgabe(titel, niveaus)
    for t in a["niveaus"].values():
        t["items"][0] |= {"p": 2, "b": "Ansatz 1, Ergebnis 1"}
        t["items"][1] |= {"p": 1, "b": ""}
    return a


def folie(titel: str, art: str = "erklaerung", niveaus: str = "GME", **rest) -> dict:
    aufgaben = [{"niveau": n, "f": f, "l": lo} for n in niveaus for f, lo in ((r"$\frac{1}{4}+\frac{1}{4}=$", r"$\frac{1}{2}$"), ("3 + 4 =", "7"))]
    return {"art": art, "titel": titel, "punkte": [r"Die Hälfte ist $\frac{1}{2}$."], "aufgaben": aufgaben if art == "aufgaben" else [], "notiz": f"Notiz zu {titel}"} | rest


def befund(nr: int, feld: str = "sonst", neu: str = "", niveau: str = "alle", teil: int = 0, problem: str = "Das stimmt nicht.") -> dict:
    return {"nr": nr, "niveau": niveau, "teil": teil, "feld": feld, "problem": problem, "neu": neu}


def urteil(*befunde: dict) -> str:
    """Antwort der KI-Prüfung."""
    return json.dumps({"rechnung": "1/2; 7", "befunde": befunde})


class FalscherAnbieter:
    """Beantwortet Anfragen wie Eden AI und merkt sich, was gesendet wurde."""

    def __init__(self):
        self.gesendet: list[dict] = []
        self.antworten: list = []

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if r.url.path.endswith("/models"):
            return httpx.Response(200, json=MODELLE)
        self.gesendet.append({"url": str(r.url), "auth": r.headers["authorization"], **json.loads(r.content)})
        a = self.antworten.pop(0)
        if isinstance(a, int):
            return httpx.Response(a)
        text = a if isinstance(a, str) else json.dumps({"titel": "Brüche im Stadion", "folien" if a and "art" in a[0] else "aufgaben": a})
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 500}})


@pytest.fixture
def anbieter(monkeypatch):
    f = FalscherAnbieter()
    monkeypatch.setattr(dienst, "Zugang", lambda a, s="": ki.Zugang(a, s, transport=httpx.MockTransport(f)))
    return f


@pytest.fixture(autouse=True)
def umgebung(tmp_path, monkeypatch):
    """Eigener Datenordner, damit Tests nie echte Daten berühren."""
    monkeypatch.setenv("UEBUNGSBLATT_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("UEBUNGSBLATT_EDEN_KEY", "sk-geheim")
    texte.setze_sprache("de")
    unterricht = tmp_path / "Unterricht"
    cli.ein.speichere(cli.ein.Einstellungen(ordner=str(unterricht)))
    return unterricht


@pytest.fixture(autouse=True)
def ohne_texterkennung(monkeypatch):
    """Ob Tesseract installiert ist, darf die Tests nicht verändern. Die echte Erkennung prüft test_scan.py."""
    monkeypatch.setattr(ocr, "lies", lambda daten: "")


@pytest.fixture
def material(tmp_path, umgebung):
    ordner = tmp_path / "Schule"
    ordner.mkdir()
    (ordner / "brueche.txt").write_text("Aufgabe 1\nAddiere die Brüche: 1/2 + 1/4\nAufgabe 2\nKürze die Brüche 4/8 und 6/9.\nAufgabe 3\nSchreibe die Vokabeln ab.")
    (ordner / "~$brueche.docx").write_text("Sperrdatei")
    shutil.copy(FIXTURES / "scan.pdf", ordner)
    s = bp.lies_bereichsseite((FIXTURES / "m-v2-bereich.html").read_text("utf-8"))
    bp.speichere(bp.Bildungsplan(id="SEK1-M-V2", code="M", fach="Mathematik", version="V2", quelle="", importiert="", bereiche=[bp.Bereich(nr="3.1.1", titel="Zahl", stufe="5-6", standards=s)]), umgebung)
    return ordner
