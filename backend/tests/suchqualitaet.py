"""Misst, wie gut Wortsuche und Suche nach Bedeutung passende Aufgaben und Standards finden. Kein Test, sondern ein Vergleich.

    uv run python tests/suchqualitaet.py

Nutzt den echten Datenordner: Das Sprachmodell wird geladen, falls es fehlt. Der Fachplan kommt von der Webseite.
"""

import tempfile
from pathlib import Path

from suchproben import AUFGABEN, STANDARDS, WUENSCHE

from uebungsblatt import bildungsplan, dienst, erzeugen
from uebungsblatt.sammlung import Sammlung


def zeige(name: str, paare: list[tuple[list[str], set[str]]]) -> None:
    gut = [(a, g) for a, g in paare if g]
    erster = sum(bool(a) and a[0] in g for a, g in gut) / len(gut)
    drei = sum(bool(set(a[:3]) & g) for a, g in gut) / len(gut)
    unsinn = [len(a) for a, g in paare if not g]
    print(f"{name:34} Platz 1: {erster:4.0%}   unter den ersten 3: {drei:4.0%}" + (f"   Unpassendes ohne Treffer: {unsinn.count(0)} von {len(unsinn)}" if unsinn else ""))


if __name__ == "__main__":
    b = erzeugen.gemerkte_bedeutung()
    b.lade_modell()
    with tempfile.TemporaryDirectory() as heim:
        # Eigener Speicher, damit die echten Vektoren bleiben, wie sie sind.
        b._speicher = Path(heim, "vektoren.sqlite")
        ordner = Path(heim, "blaetter")
        ordner.mkdir()
        for k, text in AUFGABEN.items():
            (ordner / f"{k}.txt").write_text(text, "utf-8")
        plan = bildungsplan.importiere(next(f for f in dienst.faecher() if f.code == "M" and f.version == "V2"), bildungsplan.netz())
        for art, bed in (("Wort", None), ("Bedeutung", b)):
            s = Sammlung(Path(heim, "sammlung.sqlite"), bed)
            s.einlesen([ordner], None, None)
            zeige(f"Aufgaben, {art}", [([t.pfad.stem for t in s.suche(w)], g) for w, g in WUENSCHE])
            zeige(f"Standards, {art}", [([x.bezug for x in bildungsplan.finde_standards(plan, w, k, ["G", "M", "E"], 3, bed)], g) for k, w, g in STANDARDS])
