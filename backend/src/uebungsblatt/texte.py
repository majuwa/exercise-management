"""Schreibweisen, die Fenster und Kommandozeile gemeinsam nutzen."""

from .sammlung import Bericht


def geld(x: float) -> str:
    return f"{x * 100:.2g} US-Cent".replace(".", ",") if x < 1 else f"{x:.2f} $".replace(".", ",")


def lesebericht(b: Bericht) -> list[str]:
    zeilen = [f"{b.neu} Dateien gelesen, {b.aufgaben} Aufgaben gefunden, {b.unveraendert} Dateien unverändert."]
    if b.gesperrt:
        zeilen.append(f"{b.gesperrt} Dateien bleiben Verlagsmaterial, weil es so in uebung.toml steht.")
    return zeilen
