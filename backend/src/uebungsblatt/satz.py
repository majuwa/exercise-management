"""Setzt Arbeitsblätter mit Typst als PDF. Das Aussehen steht vollständig in der Layoutvorlage."""

import json
import re
import shutil
import tempfile
from importlib.resources import as_file, files
from pathlib import Path

import typst

from .formeln import latex_nach_typst
from .modelle import Blatt, Fehler, Niveau
from .rechnen import nachrechnen

EINGEBAUT = "standard"
HAUPTDATEI = "layout.typ"


def _stuecke(text: str) -> list[dict[str, str]]:
    """Zerlegt Text in wörtlichen Text, Formeln und Lücken. Text wird nie als Typst-Code ausgeführt."""
    aus = []
    for teil in re.split(r"(\$[^$\n]+\$|_{3,})", text):
        if not teil:
            continue
        if teil.startswith("___"):
            aus.append({"art": "luecke"})
        elif len(teil) > 2 and teil[0] == teil[-1] == "$" and not teil[1].isspace() and not teil[-2].isspace():
            try:
                aus.append({"art": "formel", "wert": latex_nach_typst(teil[1:-1])})
            except (ValueError, IndexError):
                aus.append({"art": "text", "wert": teil})
        else:
            aus.append({"art": "text", "wert": teil})
    return aus


def daten(b: Blatt, niveaus: list[Niveau], loesungen: bool) -> dict:
    """Was eine Layoutvorlage als daten.json bekommt."""
    return {
        "titel": b.titel, "fach": b.fach, "klasse": b.klasse, "loesungen": loesungen,
        "blaetter": [{
            "niveau": n,
            "aufgaben": [{
                "titel": _stuecke(a.titel), "auftrag": _stuecke(a.auftrag), "zusatz": _stuecke(a.niveaus[n].zusatz), "zeilen": a.zeilen,
                "kurz": a.zeilen == 0 and all(len(re.sub(r"\\[a-z]+|[{}$]", "", i.f)) <= 32 for i in a.niveaus[n].items),
                "items": [{"frage": _stuecke(i.f)} | ({"loesung": _stuecke(i.l), "geprueft": nachrechnen(i.f, i.l)} if loesungen else {}) for i in a.niveaus[n].items],
            } for a in b.aufgaben],
        } for n in niveaus],
    }


def layoutordner(unterricht: Path) -> Path:
    return unterricht / "layouts"


def layouts(unterricht: Path) -> list[str]:
    return [EINGEBAUT] + sorted(d.parent.name for d in layoutordner(unterricht).glob(f"*/{HAUPTDATEI}") if d.parent.name != EINGEBAUT)


def _pruefe_name(name: str) -> None:
    if not re.fullmatch(r"[\w-]+", name):
        raise Fehler("Ein Layoutname darf nur Buchstaben, Ziffern, _ und - enthalten.")


def neues_layout(unterricht: Path, name: str) -> Path:
    """Kopiert das Standardlayout als Ausgangspunkt für ein eigenes."""
    _pruefe_name(name)
    ziel = layoutordner(unterricht) / name
    if name == EINGEBAUT or ziel.exists():
        raise Fehler(f"Das Layout „{name}“ gibt es schon.")
    with as_file(files("uebungsblatt") / "layouts" / EINGEBAUT) as quelle:
        shutil.copytree(quelle, ziel)
    return ziel


def setze(b: Blatt, ziel: Path, unterricht: Path, layout: str = EINGEBAUT) -> list[Path]:
    """Ein PDF je Niveau und eines mit allen Lösungen."""
    _pruefe_name(layout)
    if layout not in layouts(unterricht):
        raise Fehler(f"Das Layout „{layout}“ gibt es nicht. Vorhanden: {', '.join(layouts(unterricht))}")
    quelle = files("uebungsblatt") / "layouts" / EINGEBAUT if layout == EINGEBAUT else layoutordner(unterricht) / layout
    auftraege = [(f"{n}.pdf", [n], False) for n in b.niveaus] + [("Lösungen.pdf", b.niveaus, True)]
    aus = []
    with as_file(quelle) as q, tempfile.TemporaryDirectory(prefix="uebungsblatt-") as tmp:
        wurzel = Path(tmp) / "satz"
        shutil.copytree(q, wurzel)
        for name, niveaus, loesungen in auftraege:
            (wurzel / "daten.json").write_text(json.dumps(daten(b, niveaus, loesungen), ensure_ascii=False), "utf-8")
            try:
                pdf = typst.compile(wurzel / HAUPTDATEI, root=wurzel)
            except typst.TypstError as e:
                raise Fehler(f"Das Layout „{layout}“ enthält einen Fehler: {e}") from e
            aus.append((ziel / name, pdf))
    ziel.mkdir(parents=True, exist_ok=True)
    for pfad, pdf in aus:
        pfad.write_bytes(pdf)
    return [p for p, _ in aus]
