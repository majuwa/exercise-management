"""Abläufe aus mehreren Schritten, die Fenster und Kommandozeile gemeinsam nutzen. Ohne Ein- und Ausgabe."""

from pathlib import Path

from . import bildungsplan, erzeugen, satz
from . import einstellungen as ein
from .ki import Zugang
from .modelle import Bildungsplan, Blatt, Fehler
from .texte import txt


def zugang(e: ein.Einstellungen, mit_schluessel: bool = True) -> Zugang:
    """Zugang zum gewählten Anbieter. Modelle und Preise lassen sich auch ohne Schlüssel lesen."""
    return Zugang(e.anbieter, ein.schluessel(e.anbieter) if mit_schluessel else "")


def pruefe_layout(e: ein.Einstellungen, layout: str) -> None:
    vorhanden = satz.layouts(e.pfad)
    if layout not in vorhanden:
        raise Fehler(txt("Das Layout „{layout}“ gibt es nicht. Vorhanden: {vorhanden}", layout=layout, vorhanden=', '.join(vorhanden)))


def erstelle(e: ein.Einstellungen, v: erzeugen.Vorhaben, z: Zugang, layout: str | None = None, frisch: bool = False) -> tuple[erzeugen.Ergebnis, Path]:
    """Erzeugt das Blatt, legt es ab und setzt die PDFs."""
    layout = layout or e.layout
    # Vor dem Senden prüfen, damit ein fehlendes Layout kein Geld kostet.
    pruefe_layout(e, layout)
    erg = erzeugen.erzeuge(v, z, e.limit, frisch)
    ordner = erzeugen.lege_ab(erg.blatt, e.pfad)
    satz.setze(erg.blatt, ordner, e.pfad, layout)
    return erg, ordner


def aendere(e: ein.Einstellungen, ordner: Path, blatt: Blatt) -> None:
    """Speichert ein geändertes Blatt samt neuen PDFs."""
    # Erst setzen, dann speichern: Bei einem Fehler bleibt der alte Stand vollständig erhalten.
    satz.setze(blatt, ordner, e.pfad, e.layout)
    ein.schreibe_json(ordner / "blatt.json", blatt.model_dump())


def faecher() -> list[bildungsplan.FachEintrag]:
    return bildungsplan.lies_faecher(bildungsplan.netz()(bildungsplan.LISTE))


def lade_plan(e: ein.Einstellungen, fach: bildungsplan.FachEintrag) -> Bildungsplan:
    """Holt einen Fachplan und legt ihn im Unterrichtsordner ab."""
    plan = bildungsplan.importiere(fach, bildungsplan.netz())
    bildungsplan.speichere(plan, e.pfad)
    return plan
