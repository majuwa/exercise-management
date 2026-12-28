"""Schreibweisen, die Fenster und Kommandozeile gemeinsam nutzen."""


def geld(x: float) -> str:
    return f"{x * 100:.2g} US-Cent".replace(".", ",") if x < 1 else f"{x:.2f} $".replace(".", ",")
