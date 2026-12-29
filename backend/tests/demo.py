"""Startet die Oberfläche im Browser mit Beispielmaterial und nachgestellter KI. Kostet nichts und berührt keine echten Daten.

    uv run python tests/demo.py [PORT]

Alles liegt in einem Wegwerfordner. Nur die KI ist nachgestellt; Bildungspläne kommen wirklich von der Webseite.
"""

import copy
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import httpx
from conftest import FIXTURES, MODELLE, FalscherAnbieter

from uebungsblatt import dienst, gui, ki

MATERIAL = {
    "brueche-ueben.md": """Aufgabe 1: Brüche addieren
Addiere und kürze, wenn möglich.
a) $\\frac{1}{4}+\\frac{2}{4}$
b) $\\frac{1}{6}+\\frac{3}{6}$

Aufgabe 2: Brüche vergleichen
Setze <, > oder = ein.
a) $\\frac{1}{2}$ ___ $\\frac{3}{4}$

Aufgabe 3: Brüche im Alltag
In einer Klasse mit 24 Kindern kommen $\\frac{3}{8}$ mit dem Rad. Wie viele Kinder sind das?
""",
    "umfang-rechteck.txt": "Aufgabe 1: Umfang\nBerechne den Umfang eines Rechtecks mit a = 5 cm und b = 3 cm.\nAufgabe 2: Zaun\nEin Garten ist 12 m lang und 8 m breit. Wie lang wird der Zaun?",
    "uebung.toml": 'fach = "M"\nklasse = "6"\n',
}


def _aufgabe(titel: str, auftrag: str, zeilen: int, **niveaus: list[tuple[str, str]]) -> dict:
    return {"titel": titel, "auftrag": auftrag, "zeilen": zeilen,
            "niveaus": {n: {"zusatz": "", "items": [{"f": f, "l": lo} for f, lo in items]} for n, items in niveaus.items()}}


# Die zweite Lösung für G ist absichtlich falsch, damit man den Hinweis der App sieht.
ANTWORT = [
    _aufgabe("Tore im Turnier", "Addiere die Brüche.", 0,
             G=[(r"$\frac{1}{5}+\frac{2}{5}=$ ___", r"$\frac{3}{5}$"), (r"$\frac{3}{8}+\frac{1}{8}=$ ___", r"$\frac{4}{16}$")],
             M=[(r"$\frac{1}{2}+\frac{1}{4}=$ ___", r"$\frac{3}{4}$"), (r"$\frac{2}{3}+\frac{1}{6}=$ ___", r"$\frac{5}{6}$")],
             E=[(r"$\frac{2}{3}+\frac{3}{4}=$ ___", r"$\frac{17}{12}$"), (r"$1\frac{1}{2}+\frac{2}{5}=$ ___", r"$\frac{19}{10}$")]),
    _aufgabe("Auf der Tribüne", "Rechne und antworte mit einem Satz.", 3,
             G=[(r"Von den Fans sind $\frac{2}{6}$ Kinder und $\frac{3}{6}$ Eltern. Welcher Anteil ist das zusammen?", r"Zusammen sind es $\frac{5}{6}$.")],
             M=[(r"Von 60 Plätzen sind $\frac{3}{4}$ besetzt. Wie viele Plätze sind frei?", "15 Plätze sind frei.")],
             E=[(r"Am Samstag sind $\frac{2}{5}$ der 240 Plätze besetzt, am Sonntag $\frac{5}{8}$. Wie viele Fans kommen am Sonntag mehr?", "Am Sonntag kommen 54 Fans mehr.")]),
    _aufgabe("Pause", "Kürze so weit wie möglich.", 0,
             G=[(r"$\frac{2}{4}=$ ___", r"$\frac{1}{2}$"), (r"$\frac{3}{9}=$ ___", r"$\frac{1}{3}$")],
             M=[(r"$\frac{6}{8}=$ ___", r"$\frac{3}{4}$"), (r"$\frac{10}{15}=$ ___", r"$\frac{2}{3}$")],
             E=[(r"$\frac{18}{24}=$ ___", r"$\frac{3}{4}$"), (r"$\frac{42}{56}=$ ___", r"$\frac{3}{4}$")]),
]


def _pruefaufgaben() -> list[dict]:
    """Dieselben Aufgaben mit Punkten, als Klassenarbeit. Hier stimmt jede Lösung."""
    aus = copy.deepcopy(ANTWORT)
    aus[0]["niveaus"]["G"]["items"][1]["l"] = r"$\frac{1}{2}$"
    for a, punkte, wofuer in zip(aus, (2, 4, 1), ("Gleicher Nenner 1, Ergebnis 1", "Ansatz 1, Rechnung 2, Antwortsatz 1", ""), strict=True):
        for t in a["niveaus"].values():
            t["items"] = [i | {"p": punkte, "b": wofuer} for i in t["items"]]
    return aus


def _folie(art: str, titel: str, punkte: list[str], notiz: str, **niveaus: list[tuple[str, str]]) -> dict:
    return {"art": art, "titel": titel, "punkte": punkte, "notiz": notiz, "aufgaben": [{"niveau": n, "f": f, "l": lo} for n, items in niveaus.items() for f, lo in items]}


FOLIEN = [
    _folie("frage", "Wer hat mehr Pizza?", [r"Mia isst $\frac{1}{2}$ Pizza und danach noch $\frac{1}{4}$.", r"Ben isst $\frac{2}{3}$ Pizza.", "Wer hat mehr gegessen? Begründe."],
           "Zwei Minuten zu zweit überlegen lassen, dann Vermutungen sammeln. Noch nicht auflösen."),
    _folie("erklaerung", "Brüche mit gleichem Nenner", ["Der Nenner sagt, in wie viele gleiche Teile das Ganze zerlegt ist.", "Bei gleichem Nenner addierst du nur die Zähler.", r"$\frac{1}{5}+\frac{2}{5}=\frac{3}{5}$"],
           "Typischer Fehler: Auch die Nenner werden addiert."),
    _folie("beispiel", "Verschiedene Nenner", [r"Aufgabe: $\frac{1}{2}+\frac{1}{4}$", r"Gemeinsamer Nenner ist 4: $\frac{1}{2}=\frac{2}{4}$", r"Zähler addieren: $\frac{2}{4}+\frac{1}{4}=\frac{3}{4}$"],
           "Schritte an der Tafel mitzeichnen."),
    _folie("aufgaben", "Jetzt du", ["Berechne und kürze, wenn möglich."], "Zehn Minuten Einzelarbeit, danach zu zweit vergleichen.",
           G=[(r"$\frac{1}{7}+\frac{3}{7}$", r"$\frac{4}{7}$"), (r"$\frac{3}{8}+\frac{1}{8}$", r"$\frac{1}{2}$")],
           M=[(r"$\frac{1}{2}+\frac{1}{6}$", r"$\frac{2}{3}$"), (r"$\frac{3}{4}+\frac{1}{8}$", r"$\frac{7}{8}$")],
           E=[(r"$\frac{5}{6}+\frac{3}{4}$", r"$\frac{19}{12}$"), (r"$1\frac{1}{2}+\frac{2}{5}$", r"$\frac{19}{10}$")]),
    _folie("merke", "Das nimmst du mit", ["Erst gleichen Nenner herstellen.", "Dann Zähler addieren, der Nenner bleibt.", "Zum Schluss kürzen, wenn es geht."], "Von der Klasse in eigenen Worten formulieren lassen."),
]


def _befund(nr: int, niveau: str, teil: int, feld: str, problem: str, neu: str = "") -> dict:
    return {"nr": nr, "niveau": niveau, "teil": teil, "feld": feld, "problem": problem, "neu": neu}


BEFUNDE = [
    _befund(1, "G", 2, "loesung", "Die Nenner wurden mitaddiert. Richtig ist 4 Achtel, gekürzt ein Halb.", r"$\frac{1}{2}$"),
    _befund(2, "M", 1, "sonst", "Mit nur einer Teilaufgabe übt Niveau M hier weniger als in den anderen Aufgaben."),
]
BEFUNDE_FOLIEN = [_befund(3, "alle", 2, "punkt", "Es fehlt, warum 4 der gemeinsame Nenner ist.", r"4 ist ein Vielfaches von 2, also gemeinsamer Nenner: $\frac{1}{2}=\frac{2}{4}$")]


# Weitere Modelle für die Auswahl in den Einstellungen: US-Dollar je Million Token hinein und heraus. Die Preise sind Beispiele.
WEITERE_MODELLE = {"mistral-5-nano": (0.042, 0.12), "gemma-4-31b-it": (0.083, 0.14), "claude-haiku-5.5": (0.1, 0.5), "mistral-large-4-0": (0.7, 2.1), "gemini-4-neon": (3, 15)}


def _modell(id: str, ein: float, aus: float) -> dict:
    m = copy.deepcopy(MODELLE["data"][0]) | {"id": id}
    m["endpoints"][0]["pricing"] = {"input_cost_per_token": ein / 1e6, "output_cost_per_token": aus / 1e6}
    return m


class DemoAnbieter(FalscherAnbieter):
    """Antwortet auf jede Anfrage mit demselben Blatt (bei einer Klassenarbeit mit Punkten), denselben fünf Folien oder denselben Befunden, gekürzt auf die gewünschte Zahl von Aufgaben."""

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if not r.url.path.endswith("/models"):
            felder = json.loads(r.content)["response_format"]["json_schema"]["schema"]["properties"]
            if "befunde" in felder:
                ist_folien = "punkt" in felder["befunde"]["items"]["properties"]["feld"]["enum"]
                self.antworten.append(json.dumps({"rechnung": "", "befunde": BEFUNDE_FOLIEN if ist_folien else BEFUNDE}))
            elif "folien" in felder:
                niveaus = felder["folien"]["items"]["properties"]["aufgaben"]["items"]["properties"]["niveau"]["enum"]
                self.antworten.append([f | {"aufgaben": [a for a in f["aufgaben"] if a["niveau"] in niveaus]} for f in FOLIEN])
            else:
                niveaus = felder["aufgaben"]["items"]["properties"]["niveaus"]["properties"]
                mit_punkten = "p" in next(iter(niveaus.values()))["properties"]["items"]["items"]["properties"]
                self.antworten.append([a | {"niveaus": {n: a["niveaus"][n] for n in niveaus}} for a in (_pruefaufgaben() if mit_punkten else ANTWORT)])
        return super().__call__(r)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8123
    with tempfile.TemporaryDirectory(prefix="uebungsblatt-demo-") as heim:
        os.environ.update(HOME=heim, USERPROFILE=heim, UEBUNGSBLATT_DATEN=f"{heim}/daten", UEBUNGSBLATT_EDEN_KEY="demo")
        mathe = Path(heim, "Documents", "Mathe")
        for name, text in MATERIAL.items():
            (mathe / name).parent.mkdir(parents=True, exist_ok=True)
            (mathe / name).write_text(text, "utf-8")
        shutil.copy(FIXTURES / "brueche.docx", mathe)
        shutil.copy(FIXTURES / "scan.pdf", mathe)
        MODELLE["data"] += [_modell(id, *preise) for id, preise in WEITERE_MODELLE.items()]
        falsch = httpx.MockTransport(DemoAnbieter())
        dienst.Zugang = lambda a, s="": ki.Zugang(a, s, transport=falsch)
        gui.native.find_open_port = lambda *a: port
        gui.secrets.token_urlsafe = lambda n: "demo"
        print(f"Demo: http://127.0.0.1:{port}/?k=demo   Beispielmaterial: ~/Documents/Mathe")
        gui.starte(fenster=False)
