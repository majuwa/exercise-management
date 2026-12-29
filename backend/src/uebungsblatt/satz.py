"""Setzt Arbeitsblätter, Klassenarbeiten und Folien mit Typst als PDF. Das Aussehen steht vollständig in der Layoutvorlage."""

import json
import re
import shutil
import tempfile
from importlib.resources import as_file, files
from pathlib import Path

import typst

from . import folien
from .arbeit import notengrenzen, punkte, punkte_aufgabe
from .formeln import latex_nach_typst
from .modelle import Blatt, Fehler, Foliensatz, Niveau
from .rechnen import nachrechnen
from .texte import txt

EINGEBAUT = "standard"
HAUPTDATEI = "layout.typ"


def zerlege_text(text: str, luecken: bool = False) -> list[dict[str, str]]:
    """Zerlegt Text in wörtlichen Text, Formeln und, wenn gewünscht, Lücken. Text wird nie als Typst-Code ausgeführt."""
    aus = []
    for teil in re.split(r"(\$[^$\n]+\$|_{3,})" if luecken else r"(\$[^$\n]+\$)", text):
        if not teil:
            continue
        if luecken and teil.startswith("___"):
            aus.append({"art": "luecke"})
        elif len(teil) > 2 and teil[0] == teil[-1] == "$" and not teil[1].isspace() and not teil[-2].isspace():
            try:
                aus.append({"art": "formel", "wert": latex_nach_typst(teil[1:-1]), "latex": teil[1:-1]})
            except (ValueError, IndexError):
                aus.append({"art": "text", "wert": teil})
        else:
            aus.append({"art": "text", "wert": teil})
    return aus


def _stuecke(text: str) -> list[dict[str, str]]:
    return zerlege_text(text, luecken=True)


def daten(b: Blatt, niveaus: list[Niveau], loesungen: bool) -> dict:
    """Was eine Layoutvorlage als daten.json bekommt."""
    rahmen = b.arbeit
    return {
        "arbeit": {"minuten": rahmen.minuten, "hilfsmittel": rahmen.hilfsmittel.strip() or "keine", "noten": bool(rahmen.schluessel)} if rahmen else None,
        "titel": b.titel, "fach": b.fach, "klasse": b.klasse, "loesungen": loesungen,
        "blaetter": [{
            "niveau": n, "punkte": punkte(b, n), "grenzen": [f"{g:g}".replace(".", ",") for g in notengrenzen(rahmen.schluessel, punkte(b, n))] if rahmen else [],
            "aufgaben": [{
                "titel": _stuecke(a.titel), "auftrag": _stuecke(a.auftrag), "zusatz": _stuecke(a.niveaus[n].zusatz), "zeilen": a.zeilen, "punkte": punkte_aufgabe(a, n),
                "kurz": a.zeilen == 0 and all(len(re.sub(r"\\[a-z]+|[{}$]", "", i.f)) <= 32 for i in a.niveaus[n].items),
                "items": [{"frage": _stuecke(i.f), "punkte": i.p} | ({"loesung": _stuecke(i.l), "bewertung": _stuecke(i.b), "geprueft": nachrechnen(i.f, i.l)} if loesungen else {}) for i in a.niveaus[n].items],
            } for a in b.aufgaben],
        } for n in niveaus],
    }


def falsche_ergebnisse(b: Blatt) -> list[str]:
    return [txt("Aufgabe {nummer}, Niveau {niveau}, {teil})", nummer=i, niveau=n, teil=chr(96 + k)) for i, a in enumerate(b.aufgaben, 1) for n, t in a.niveaus.items()
            for k, item in enumerate(t.items, 1) if nachrechnen(item.f, item.l) is False]


def layoutordner(unterricht: Path) -> Path:
    return unterricht / "layouts"


def layouts(unterricht: Path) -> list[str]:
    return [EINGEBAUT] + sorted(d.parent.name for d in layoutordner(unterricht).glob(f"*/{HAUPTDATEI}") if d.parent.name != EINGEBAUT)


def kann_arbeiten(unterricht: Path, layout: str) -> bool:
    """Eigene Layouts ohne „daten.arbeit“ würden Punkte und Arbeitszeit einfach weglassen."""
    return layout == EINGEBAUT or "daten.arbeit" in (layoutordner(unterricht) / layout / HAUPTDATEI).read_text("utf-8")


def _pruefe_name(name: str) -> None:
    if not re.fullmatch(r"[\w-]+", name):
        raise Fehler(txt("Ein Layoutname darf nur Buchstaben, Ziffern, _ und - enthalten."))


def neues_layout(unterricht: Path, name: str) -> Path:
    """Kopiert das Standardlayout als Ausgangspunkt für ein eigenes."""
    _pruefe_name(name)
    ziel = layoutordner(unterricht) / name
    if name == EINGEBAUT or ziel.exists():
        raise Fehler(txt("Das Layout „{name}“ gibt es schon.", name=name))
    with as_file(files("uebungsblatt") / "layouts" / EINGEBAUT) as quelle:
        shutil.copytree(quelle, ziel)
    return ziel


def _uebersetze(b: Blatt, unterricht: Path, layout: str, auftraege: list[tuple[list[Niveau], bool]], **optionen) -> list:
    _pruefe_name(layout)
    if layout not in layouts(unterricht):
        raise Fehler(txt("Das Layout „{layout}“ gibt es nicht. Vorhanden: {vorhanden}", layout=layout, vorhanden=', '.join(layouts(unterricht))))
    if b.arbeit and not kann_arbeiten(unterricht, layout):
        layout = EINGEBAUT
    quelle = files("uebungsblatt") / "layouts" / EINGEBAUT if layout == EINGEBAUT else layoutordner(unterricht) / layout
    with as_file(quelle) as q:
        return _typst([q], layout, [daten(b, niveaus, loesungen) for niveaus, loesungen in auftraege], **optionen)


def _typst(ordner: list[Path], name: str, auftraege: list[dict], **optionen) -> list:
    """Setzt jeden Auftrag in einem Wegwerfordner mit den Dateien aus allen Ordnern; spätere ersetzen frühere."""
    aus = []
    with tempfile.TemporaryDirectory(prefix="uebungsblatt-") as tmp:
        wurzel = Path(tmp) / "satz"
        for o in ordner:
            shutil.copytree(o, wurzel, dirs_exist_ok=True)
        for a in auftraege:
            (wurzel / "daten.json").write_text(json.dumps(a, ensure_ascii=False), "utf-8")
            try:
                aus.append(typst.compile(wurzel / HAUPTDATEI, root=wurzel, **optionen))
            except typst.TypstError as e:
                raise Fehler(txt("Das Layout „{layout}“ enthält einen Fehler: {e}", layout=name, e=e)) from e
    return aus


def _setze_folien(s: Foliensatz, **optionen):
    alle = folien.seiten(s)
    auftrag = {
        "titel": s.titel,
        "masse": {"breite": folien.BREITE, "hoehe": folien.HOEHE, "rand": folien.RAND, "oben": folien.OBEN, "innen": folien.INNEN, "abstand": folien.ABSTAND,
                  "anweisung": folien.ANWEISUNG, "schrift": folien.SCHRIFT, "klein": folien.SCHRIFT_KLEIN},
        "seiten": [{"titel": zerlege_text(p.titel), "untertitel": p.untertitel, "zeilen": [zerlege_text(z) for z in p.zeilen], "spaltenbreite": folien.spaltenbreite(len(p.spalten) or 1),
                    "spalten": [{"niveau": sp.niveau, "zeilen": [zerlege_text(z) for z in sp.zeilen]} for sp in p.spalten]} for p in alle],
    }
    with as_file(files("uebungsblatt") / "layouts") as q:
        return _typst([q / EINGEBAUT, q / "folien"], "folien", [auftrag], **optionen)[0]


def folien_pdf(s: Foliensatz) -> bytes:
    return _setze_folien(s)


def folienbilder(s: Foliensatz) -> list[bytes]:
    """Alle Seiten als PNG, für die Vorschau."""
    # Mindestens zwei Seiten hat jeder Foliensatz, denn die Titelseite kommt immer dazu.
    return _setze_folien(s, format="png", ppi=72)


def seitenbilder(b: Blatt, unterricht: Path, layout: str, niveau: Niveau, loesungen: bool) -> list[bytes]:
    """Die Seiten eines Blatts als PNG, für die Vorschau."""
    bilder = _uebersetze(b, unterricht, layout, [([niveau], loesungen)], format="png", ppi=110)[0]
    return bilder if isinstance(bilder, list) else [bilder]


def setze(b: Blatt, ziel: Path, unterricht: Path, layout: str = EINGEBAUT) -> list[Path]:
    """Ein PDF je Niveau und eines mit allen Lösungen."""
    namen = [f"{n}.pdf" for n in b.niveaus] + ["Lösungen.pdf"]
    pdfs = _uebersetze(b, unterricht, layout, [([n], False) for n in b.niveaus] + [(b.niveaus, True)])
    ziel.mkdir(parents=True, exist_ok=True)
    for name, pdf in zip(namen, pdfs, strict=True):
        (ziel / name).write_bytes(pdf)
    return [ziel / n for n in namen]
