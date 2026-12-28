import json
from pathlib import Path

import httpx
import pytest

from uebungsblatt import cli, ki

FIXTURES = Path(__file__).parents[2] / "tests" / "fixtures"

MODELLE = {"data": [{
    "id": "mistral-5-flash", "mode": "chat", "regions": [{"code": "eu"}], "capabilities": {"supports_response_schema": True, "supports_reasoning": True},
    "reasoning": {"supported_efforts": ["high", "low"]}, "pricing": {"input_cost_per_token": 7e-8, "output_cost_per_token": 2e-7},
    "endpoints": [{"regions": [{"code": "eu"}], "pricing": {"input_cost_per_token": 9e-8, "output_cost_per_token": 2.6e-7}}],
}, {"id": "nur-usa", "mode": "chat", "regions": [{"code": "us"}], "capabilities": {"supports_response_schema": True}}]}


def aufgabe(titel: str, niveaus: str = "GME") -> dict:
    return {"titel": titel, "auftrag": "Berechne.", "zeilen": 0, "niveaus": {
        n: {"zusatz": "", "items": [{"f": r"$\frac{1}{4}+\frac{1}{4}=$ ___", "l": r"$\frac{1}{2}$"}, {"f": "3 + 4 =", "l": "7"}]} for n in niveaus}}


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
        text = a if isinstance(a, str) else json.dumps({"titel": "Brüche im Stadion", "aufgaben": a})
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 500}})


@pytest.fixture
def anbieter(monkeypatch):
    f = FalscherAnbieter()
    monkeypatch.setattr(cli, "Zugang", lambda a, s="": ki.Zugang(a, s, transport=httpx.MockTransport(f)))
    return f


@pytest.fixture(autouse=True)
def umgebung(tmp_path, monkeypatch):
    """Eigener Datenordner, damit Tests nie echte Daten berühren."""
    monkeypatch.setenv("UEBUNGSBLATT_DATEN", str(tmp_path / "daten"))
    monkeypatch.setenv("UEBUNGSBLATT_EDEN_KEY", "sk-geheim")
    unterricht = tmp_path / "Unterricht"
    cli.ein.speichere(cli.ein.Einstellungen(ordner=str(unterricht)))
    return unterricht
