"""Abläufe aus mehreren Schritten, die Fenster und Kommandozeile gemeinsam nutzen. Ohne Ein- und Ausgabe."""

import hashlib
from pathlib import Path

from . import bilder, bildungsplan, erzeugen, praesentation, pruefung, satz
from . import einstellungen as ein
from .bedeutung import Fortschritt, still
from .ki import BLATT, FOLIEN, Zugang, schaetze
from .modelle import NIVEAUS, Bildungsplan, Blatt, Fehler, Foliensatz, Pruefung
from .sammlung import Bericht
from .texte import txt


def zugang(e: ein.Einstellungen, mit_schluessel: bool = True) -> Zugang:
    """Zugang zum gewählten Anbieter. Modelle und Preise lassen sich auch ohne Schlüssel lesen."""
    return Zugang(e.anbieter, ein.schluessel(e.anbieter) if mit_schluessel else "")


def modellpreise(e: ein.Einstellungen, z: Zugang) -> dict[str, tuple[float, float]]:
    """Je Modell die erwarteten Kosten für ein übliches Blatt (4 Aufgaben, alle Niveaus) und für dessen KI-Prüfung."""
    # So lang ist eine Anfrage mit drei Standards und drei Vorlagen ungefähr.
    anfrage, niveaus = "x" * 2500, list(NIVEAUS)
    return {m.id: (schaetze(anfrage, BLATT, 4, niveaus, m)[2], pruefung.schaetze_vorab(e, BLATT, anfrage, 4, niveaus, m)[0]) for m in z.modelle()}


def pruefe_layout(e: ein.Einstellungen, layout: str) -> None:
    vorhanden = satz.layouts(e.pfad)
    if layout not in vorhanden:
        raise Fehler(txt("Das Layout „{layout}“ gibt es nicht. Vorhanden: {vorhanden}", layout=layout, vorhanden=', '.join(vorhanden)))


def erstelle(e: ein.Einstellungen, v: erzeugen.Vorhaben, z: Zugang, layout: str | None = None, frisch: bool = False, pruefen: bool = False) -> tuple[erzeugen.Ergebnis, Path]:
    """Erzeugt Arbeitsblatt, Klassenarbeit oder Folien, legt sie ab, schreibt die fertigen Dateien und lässt sie, wenn gewünscht, von der KI prüfen."""
    layout = layout or e.layout
    # Vor dem Senden prüfen, damit ein fehlendes Layout kein Geld kostet. Folien benutzen keines.
    if v.art is not FOLIEN:
        pruefe_layout(e, layout)
    erg = erzeugen.erzeuge(v, z, e.limit, frisch)
    ordner = erzeugen.lege_ab(erg.werk, e.pfad)
    if isinstance(erg.werk, Foliensatz):
        speichere_folien(ordner, erg.werk)
    else:
        satz.setze(erg.werk, ordner, e.pfad, layout)
    if pruefen:
        # Alles Bezahlte liegt schon im Ordner. Misslingt die Prüfung, geht deshalb nichts verloren.
        try:
            erg.werk.pruefung, kosten, geschaetzt = pruefe(e, ordner, z, frisch=frisch)
            erg.kosten += kosten
            erg.geschaetzt |= geschaetzt
            erg.aus_speicher &= not kosten
        except Fehler as x:
            erg.pruef_fehler = str(x)
    return erg, ordner


def pruefe(e: ein.Einstellungen, ordner: Path, z: Zugang, v: erzeugen.Pruefvorhaben | None = None, frisch: bool = False) -> tuple[Pruefung, float, bool]:
    """Lässt ein fertiges Blatt oder Folien von der KI prüfen und legt die Befunde dazu."""
    p, kosten, geschaetzt = erzeugen.pruefe(v or erzeugen.plane_pruefung(e, z, erzeugen.lies_werk(ordner)), z, e.limit, frisch)
    # Neu lesen, denn inzwischen kann jemand das Blatt geändert haben.
    speichere_quelle(ordner, erzeugen.lies_werk(ordner).model_copy(update={"pruefung": p}))
    return p, kosten, geschaetzt


def speichere_quelle(ordner: Path, werk: Blatt | Foliensatz) -> None:
    """Speichert nur die Quelle. Genügt, wenn sich an den fertigen Dateien nichts ändert."""
    ein.schreibe_json(ordner / erzeugen.quelldatei(werk), werk.model_dump())


def speichere_folien(ordner: Path, s: Foliensatz) -> Path:
    """Schreibt PowerPoint, PDF und Quelle. Eine in PowerPoint geänderte Datei bleibt erhalten, dann entsteht eine neue daneben."""
    # Erst alles berechnen, dann schreiben: Bei einem Fehler bleibt der alte Stand erhalten.
    pptx, pdf = praesentation.schreibe(s), satz.folien_pdf(s)
    ziel = ordner / Path(s.pptx).name
    if ziel.exists() and hashlib.sha256(ziel.read_bytes()).hexdigest() != s.pptx_summe:
        nr = 2
        while (ziel := ordner / f"Folien ({nr}).pptx").exists():
            nr += 1
    ziel.write_bytes(pptx)
    (ordner / "Folien.pdf").write_bytes(pdf)
    neu = s.model_copy(update={"pptx": ziel.name, "pptx_summe": hashlib.sha256(pptx).hexdigest()})
    ein.schreibe_json(ordner / erzeugen.FOLIENDATEI, neu.model_dump())
    return ziel


def aendere(e: ein.Einstellungen, ordner: Path, blatt: Blatt) -> None:
    """Speichert ein geändertes Blatt samt neuen PDFs."""
    # Erst setzen, dann speichern: Bei einem Fehler bleibt der alte Stand vollständig erhalten.
    satz.setze(blatt, ordner, e.pfad, e.layout)
    ein.schreibe_json(ordner / erzeugen.BLATTDATEI, blatt.model_dump())


def neues_bild(ordner: Path, datei: Path | bytes) -> str:
    """Legt ein von der Lehrkraft gewähltes Bild zum Blatt und gibt seinen Namen zurück."""
    ziel = ordner / "bilder"
    if isinstance(datei, Path):
        return bilder.lies_datei(datei, ziel)
    if name := bilder.merke(datei, ziel):
        return name
    raise Fehler(txt("Dieses Bild lässt sich nicht lesen. Möglich sind zum Beispiel PNG und JPEG."))


def setze_bild(e: ein.Einstellungen, ordner: Path, nummer: int, datei: Path | None) -> None:
    """Fügt ein Bild bei einer Aufgabe ein oder nimmt es mit None wieder heraus."""
    blatt = erzeugen.lies_blatt(ordner / erzeugen.BLATTDATEI)
    if not 1 <= nummer <= len(blatt.aufgaben):
        raise Fehler(txt("Aufgabe {nummer} gibt es auf diesem Blatt nicht.", nummer=nummer))
    blatt.aufgaben[nummer - 1].bild = neues_bild(ordner, datei) if datei else ""
    blatt.aufgaben[nummer - 1].bildtext = ""
    aendere(e, ordner, blatt)


def faecher() -> list[bildungsplan.FachEintrag]:
    return bildungsplan.lies_faecher(bildungsplan.netz()(bildungsplan.LISTE))


def lade_plan(e: ein.Einstellungen, fach: bildungsplan.FachEintrag, fortschritt: Fortschritt = still) -> Bildungsplan:
    """Holt einen Fachplan und legt ihn im Unterrichtsordner ab."""
    plan = bildungsplan.importiere(fach, bildungsplan.netz())
    bildungsplan.speichere(plan, e.pfad)
    if b := erzeugen.bedeutung(e):
        bildungsplan.gleiche_bedeutung_ab(plan, b, fortschritt)
    return plan


def lies_ein(e: ein.Einstellungen, pfade: list[Path], fach: str | None = None, klasse: str | None = None, fortschritt: Fortschritt = still) -> Bericht:
    """Liest Dateien in die Sammlung ein und bereitet die Suche nach Bedeutung vor."""
    s = erzeugen.sammlung(e)
    b = s.einlesen(pfade, fach, klasse)
    s.gleiche_bedeutung_ab(fortschritt)
    return b


def entferne(e: ein.Einstellungen, pfad: Path) -> int:
    """Nimmt Dateien aus der Sammlung, samt ihren Vektoren."""
    s = erzeugen.sammlung(e)
    zahl = s.entfernen(pfad)
    s.gleiche_bedeutung_ab(still)
    return zahl


def stelle_suche_ein(e: ein.Einstellungen, suche: str, fortschritt: Fortschritt = still) -> ein.Einstellungen:
    """Schaltet die Suche nach Bedeutung ein (Modell laden, alles Vorhandene vorbereiten) oder aus (Platz freigeben)."""
    neu = e.model_copy(update={"suche": suche})
    b = erzeugen.gemerkte_bedeutung()
    if suche == "lokal":
        b.lade_modell(fortschritt)
        erzeugen.sammlung(neu).gleiche_bedeutung_ab(fortschritt)
        for plan in bildungsplan.lade(neu.pfad):
            bildungsplan.gleiche_bedeutung_ab(plan, b, fortschritt)
        ein.speichere(neu)
    else:
        # Erst umstellen, damit keine Suche mehr nach dem Modell greift.
        ein.speichere(neu)
        b.loesche()
    return neu
