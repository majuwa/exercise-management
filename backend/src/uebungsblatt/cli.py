"""Kommandozeile. Enthält nur Ein- und Ausgabe; die Abläufe stehen in dienst.py."""

import contextlib
import functools
import sys
from pathlib import Path
from typing import Annotated, Literal

import typer
from pydantic import ValidationError

from . import ableiten, auftrag, bildungsplan, dienst, erzeugen, pruefung, satz, stunde
from . import einstellungen as ein
from . import folien as folienseiten
from .arbeit import lies_schluessel, punktezeile, zeige_schluessel
from .ki import FOLIEN, KLASSENARBEIT, Zugang
from .modelle import NIVEAUS, Anbieter, Blatt, Fehler, Foliensatz
from .praesentation import klartext
from .texte import geld, lesebericht, pruefpreis, setze_sprache, txt

app = typer.Typer(help="Neue Arbeitsblätter aus eigenen Arbeitsblättern und dem Bildungsplan.", no_args_is_help=True, pretty_exceptions_enable=False, add_completion=False)
@app.callback()
def vorab() -> None:
    """Neue Arbeitsblätter aus eigenen Arbeitsblättern und dem Bildungsplan."""
    # Bei fehlerhaften Einstellungen bleibt es bei Deutsch; der Befehl selbst meldet den Fehler.
    with contextlib.suppress(Fehler):
        setze_sprache(ein.lade().sprache)


plan_app = typer.Typer(help="Bildungspläne laden und durchsuchen.", no_args_is_help=True)
layout_app = typer.Typer(help="Eigene Layouts für die PDFs.", no_args_is_help=True)
app.add_typer(plan_app, name="plan")
app.add_typer(layout_app, name="layout")

Fach = Annotated[str, typer.Option("--fach", "-f", help="Kürzel oder Name, z. B. M oder Mathematik")]
Klasse = Annotated[str, typer.Option("--klasse", "-k", help="Klassenstufe, z. B. 6")]
Pruefen = Annotated[bool | None, typer.Option("--pruefen/--nicht-pruefen", help="danach von der KI prüfen lassen, kostet eine zweite Anfrage; sonst gilt die Einstellung")]


def meldet(f):
    """Bekannte Probleme als einen Satz ausgeben statt als Programmfehler."""

    @functools.wraps(f)
    def huelle(*a, **k):
        try:
            return f(*a, **k)
        except Fehler as e:
            _zeige_fortschritt("")
            typer.secho(str(e), fg="red", err=True)
            raise typer.Exit(1) from None

    return huelle


@app.command()
@meldet
def einlesen(
    pfade: Annotated[list[Path], typer.Argument(help="Dateien oder Ordner: pdf, docx, doc, pptx, ppt, md, txt")],
    fach: Annotated[str | None, typer.Option("--fach", "-f")] = None,
    klasse: Annotated[str | None, typer.Option("--klasse", "-k")] = None,
    fotos: Annotated[bool, typer.Option("--fotos", help="auch Fotos (JPEG, PNG, HEIC) aus Ordnern lesen; einzeln genannte Fotos werden immer gelesen")] = False,
):
    """Arbeitsblätter in die Sammlung aufnehmen oder aktualisieren."""
    b = dienst.lies_ein(ein.lade(), pfade, fach, klasse, _zeige_fortschritt, fotos)
    _zeige_bericht(b)


def _zeige_fortschritt(text: str) -> None:
    # Im Terminal eine Zeile, die sich erneuert. In eine Datei umgeleitet stört sie nur.
    if sys.stderr.isatty():
        typer.echo(f"\r\033[K{text}", nl=False, err=True)


def _zeige_bericht(b) -> None:
    _zeige_fortschritt("")
    typer.echo("\n".join(lesebericht(b)))
    for pfad, text in b.fehler:
        typer.secho(f"  {pfad.name}: {text}", fg="yellow")


@app.command()
@meldet
def sammlung(suche: Annotated[str, typer.Argument(help="Suchbegriff; leer zeigt alles")] = "", fach: Fach = "", klasse: Klasse = "",
             alles: Annotated[bool, typer.Option("--text", help="ganzen Text zeigen")] = False):
    """Aufgaben in der Sammlung suchen."""
    s = erzeugen.sammlung(ein.lade())
    treffer = s.suche(suche, fach, klasse) if suche else s.alle(fach, klasse)
    if not treffer:
        typer.echo(txt("Nichts gefunden."))
    for t in treffer[:30]:
        typer.echo(f"{t.id:>5}  {t.titel}  [{t.pfad.name}]" + (txt("  (erkannt, bitte prüfen)") if t.ungeprueft else ""))
        if alles:
            typer.echo("       " + t.text.replace("\n", "\n       ") + "\n")
    if len(treffer) > 30:
        typer.echo(txt("… und {zahl} weitere", zahl=len(treffer) - 30))


@app.command()
@meldet
def text(nummer: Annotated[int, typer.Argument(help="Nummer der Aufgabe in der Sammlung")],
         aus: Annotated[Path | None, typer.Option("--aus", help="neuen Text aus dieser Datei übernehmen")] = None,
         aendern: Annotated[bool, typer.Option("--aendern", help="im Texteditor ändern")] = False):
    """Den Text einer Aufgabe zeigen und verbessern, zum Beispiel nach der Texterkennung."""
    e = ein.lade()
    t = next((t for t in erzeugen.sammlung(e).alle() if t.id == nummer), None)
    if t is None:
        raise Fehler(txt("Aufgabe {nummer} gibt es in der Sammlung nicht.", nummer=nummer))
    neu = None
    if aus:
        try:
            neu = aus.read_text("utf-8")
        except (OSError, UnicodeDecodeError):
            raise Fehler(txt("{datei} gibt es nicht.", datei=aus)) from None
    elif aendern:
        neu = typer.edit(t.text)
    if neu is None:
        typer.echo(t.text)
        return
    dienst.aendere_text(e, nummer, neu)
    typer.echo(txt("Gespeichert."))


@app.command()
@meldet
def entfernen(pfad: Path):
    """Datei oder Ordner aus der Sammlung nehmen. Die Dateien selbst bleiben."""
    typer.echo(txt("{zahl} Dateien aus der Sammlung entfernt.", zahl=dienst.entferne(ein.lade(), pfad)))


@app.command()
@meldet
def neu(
    wunsch: Annotated[str, typer.Argument(help="Was soll entstehen? Bitte keine Angaben über Schülerinnen und Schüler.")],
    fach: Fach,
    klasse: Klasse = "",
    niveaus: Annotated[str, typer.Option("--niveau", "-n", help="z. B. GME oder G")] = "GME",
    anzahl: Annotated[int, typer.Option("--anzahl", "-a", min=1, max=10)] = 4,
    vorlagen: Annotated[int, typer.Option(min=0, max=10, help="höchstens so viele Aufgaben automatisch als Vorlage verwenden")] = 3,
    aufgabe: Annotated[list[int] | None, typer.Option(help="bestimmte Aufgabe aus der Sammlung verwenden (Nummer, mehrfach möglich)")] = None,
    standard: Annotated[list[str] | None, typer.Option(help="bestimmten Standard verwenden, z. B. \"3.1.1 (16)\" (mehrfach möglich)")] = None,
    layout: Annotated[str | None, typer.Option("--layout", "-l")] = None,
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
    pruefen: Pruefen = None,
    zeichnungen: Annotated[bool, typer.Option("--zeichnungen", help="die KI darf Zahlenstrahl, Koordinatensystem, Figuren und Diagramme zeichnen lassen")] = False,
    bild: Annotated[list[str] | None, typer.Option("--bild", help="Bild einer Aufgabe aus der Sammlung verwenden, als \"NUMMER=Beschreibung\" (mehrfach möglich)")] = None,
):
    """Ein neues Arbeitsblatt erzeugen."""
    e = ein.lade()
    a = _auftrag(wunsch=wunsch, fach=fach, klasse=klasse, niveau=niveaus, anzahl=anzahl, vorlagen=vorlagen, standards=standard, layout=layout)
    _ein_blatt(e, a, aufgabe, vorschau, ja, frisch, pruefen, zeichnungen, bild)


def _bilder(e: ein.Einstellungen, angaben: list[str] | None) -> list[tuple[str, str]]:
    """Aus „NUMMER=Beschreibung“ werden Datei und Beschreibung."""
    aus = []
    alle = {t.id: t for t in erzeugen.sammlung(e).alle()} if angaben else {}
    for x in angaben or []:
        nr, _, text = x.partition("=")
        t = alle.get(int(nr)) if nr.strip().isdecimal() else None
        if t is None or not t.bilder or not text.strip():
            raise Fehler(txt("--bild braucht die Nummer einer Aufgabe mit Bild und eine Beschreibung, z. B. \"3=Rechteck 4 cm mal 6 cm\". Nicht passend: {x}", x=x))
        aus.append((t.bilder[0], text))
    return aus


def _auftrag(**felder) -> auftrag.BlattAuftrag:
    try:
        return auftrag.BlattAuftrag(**felder)
    except ValidationError as x:
        raise Fehler(x.errors()[0]["msg"].removeprefix("Value error, ")) from None


def _ein_blatt(e: ein.Einstellungen, a: auftrag.BlattAuftrag, aufgabe: list[int] | None, vorschau: bool, ja: bool, frisch: bool, pruefen: bool | None,
               zeichnungen: bool = False, bild: list[str] | None = None) -> None:
    layout = a.layout or e.layout
    dienst.pruefe_layout(e, layout)
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    v = erzeugen.plane(e, zugang, a.wunsch, fach=a.fach or "", klasse=a.klasse or "", niveaus=auftrag.lies_niveaus(a.niveau), anzahl=a.anzahl,
                      vorlagen=a.vorlagen, aufgaben=aufgabe or None, standards=a.standards or None, zeichnungen=zeichnungen, bilder=_bilder(e, bild))
    if erg := _frage_und_erstelle(e, v, zugang, layout, vorschau, ja, frisch, pruefen):
        _pruefhinweis(erg.werk)


def _frage_und_erstelle(e: ein.Einstellungen, v: erzeugen.Vorhaben, zugang: Zugang, layout: str | None, vorschau: bool, ja: bool, frisch: bool, pruefen: bool | None) -> erzeugen.Ergebnis | None:
    """Zeigt Auswahl und Preis und erzeugt nach der Rückfrage. None, wenn nichts gesendet wurde."""
    pruefen = e.pruefen if pruefen is None else pruefen
    typer.secho(txt("Standards"), bold=True)
    for s in v.inhalt.standards:
        typer.echo(f"  {s.bezug}  {next(iter(s.texte.values()))}")
    if not v.inhalt.standards:
        typer.echo(txt("  keine gefunden. Mit --standard kannst du einen nennen, mit „uebung plan laden“ einen Plan laden."))
    typer.secho(txt("Vorlagen"), bold=True)
    for t in v.vorlagen:
        typer.echo(f"  {t.id}  {t.titel}  [{t.pfad.name}]")
    if not v.vorlagen:
        typer.echo(txt("  keine passenden Aufgaben gefunden"))
    typer.echo(txt("Etwa {kosten}, höchstens {hoechstens} ({id} über {name})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.modell.id, name=zugang.name))
    if pruefen:
        typer.echo(pruefpreis(v))
    if vorschau:
        typer.echo("\n" + v.anfrage)
        return None
    if not ja and not typer.confirm(txt("Senden?"), default=True):
        typer.echo(txt("Nicht gesendet."))
        return None

    erg, ordner = dienst.erstelle(e, v, zugang, layout, frisch, pruefen)
    typer.secho(txt("Fertig: {ordner}", ordner=ordner), fg="green")
    typer.echo(txt("Aus dem Speicher, ohne neue Kosten. Mit --frisch wird neu erzeugt.") if erg.aus_speicher else txt("Kosten: {etwa}{kosten}", etwa=txt("etwa ") if erg.geschaetzt else "", kosten=geld(erg.kosten)))
    if erg.fehlend:
        text = txt("{fehlend} Folien waren unvollständig und fehlen.", fehlend=erg.fehlend) if v.art is FOLIEN else txt("{fehlend} Aufgaben waren unvollständig und fehlen.", fehlend=erg.fehlend)
        typer.secho(text, fg="yellow")
    if erg.pruef_fehler:
        typer.secho(txt("Die KI-Prüfung ist nicht gelungen: {grund}", grund=erg.pruef_fehler), fg="red")
    _zeige_befunde(erg.werk)
    return erg


def _zeige_befunde(werk: Blatt | Foliensatz) -> None:
    if werk.pruefung is None:
        return
    typer.secho(txt("KI-Prüfung"), bold=True)
    befunde = pruefung.offene(werk)
    if not befunde:
        typer.echo(txt("Keine offenen Hinweise. Bitte trotzdem selbst prüfen."))
    for b in befunde:
        typer.secho(f"  {pruefung.ort(werk, b)}: {klartext(b.problem)}", fg="yellow")
        if b.neu:
            typer.echo("    " + txt("Vorschlag: {neu}", neu=klartext(b.neu)))


@app.command()
@meldet
def pruefen(
    ordner: Annotated[Path, typer.Argument(help="Ordner eines Arbeitsblatts, einer Klassenarbeit oder von Folien")],
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
):
    """Arbeitsblatt, Klassenarbeit oder Folien samt Lösungen von der KI prüfen lassen."""
    e = ein.lade()
    werk = erzeugen.lies_werk(ordner)
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    v = erzeugen.plane_pruefung(e, zugang, werk)
    typer.echo(txt("Etwa {kosten}, höchstens {hoechstens} ({id} über {name})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.modell.id, name=zugang.name))
    if vorschau:
        typer.echo(f"\n{v.art.regeln}\n\n{v.anfrage}")
        return
    if not ja and not typer.confirm(txt("Senden?"), default=True):
        typer.echo(txt("Nicht gesendet."))
        return
    p, kosten, geschaetzt = dienst.pruefe(e, ordner, zugang, v, frisch=True)
    typer.echo(txt("Kosten: {etwa}{kosten}", etwa=txt("etwa ") if geschaetzt else "", kosten=geld(kosten)))
    _zeige_befunde(werk.model_copy(update={"pruefung": p}))


@app.command()
@meldet
def klassenarbeit(
    wunsch: Annotated[str, typer.Argument(help="Was wird geprüft? Bitte keine Angaben über Schülerinnen und Schüler.")],
    fach: Fach,
    klasse: Klasse = "",
    niveaus: Annotated[str, typer.Option("--niveau", "-n", help="z. B. GME oder G")] = "GME",
    anzahl: Annotated[int, typer.Option("--anzahl", "-a", min=1, max=10)] = 5,
    zeit: Annotated[int, typer.Option("--zeit", "-z", min=10, max=240, help="Arbeitszeit in Minuten")] = 45,
    hilfsmittel: Annotated[str, typer.Option(help="erlaubte Hilfsmittel, z. B. Taschenrechner; leer heißt keine")] = "",
    vorlagen: Annotated[int, typer.Option(min=0, max=10, help="höchstens so viele Aufgaben automatisch als Vorlage verwenden")] = 3,
    aufgabe: Annotated[list[int] | None, typer.Option(help="bestimmte Aufgabe aus der Sammlung verwenden (Nummer, mehrfach möglich)")] = None,
    standard: Annotated[list[str] | None, typer.Option(help="bestimmten Standard verwenden, z. B. \"3.1.1 (16)\" (mehrfach möglich)")] = None,
    layout: Annotated[str | None, typer.Option("--layout", "-l")] = None,
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
    pruefen: Pruefen = None,
    zeichnungen: Annotated[bool, typer.Option("--zeichnungen", help="die KI darf Zahlenstrahl, Koordinatensystem, Figuren und Diagramme zeichnen lassen")] = False,
    bild: Annotated[list[str] | None, typer.Option("--bild", help="Bild einer Aufgabe aus der Sammlung verwenden, als \"NUMMER=Beschreibung\" (mehrfach möglich)")] = None,
):
    """Eine Klassenarbeit mit Punkten und Notenschlüssel erzeugen."""
    e = ein.lade()
    a = _auftrag(wunsch=wunsch, niveau=niveaus)
    dienst.pruefe_layout(e, layout or e.layout)
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    v = erzeugen.plane(e, zugang, a.wunsch, fach=fach, klasse=klasse, niveaus=auftrag.lies_niveaus(a.niveau), anzahl=anzahl, vorlagen=vorlagen,
                       aufgaben=aufgabe or None, standards=standard or None, art=KLASSENARBEIT, minuten=zeit, hilfsmittel=hilfsmittel,
                       zeichnungen=zeichnungen, bilder=_bilder(e, bild))
    if erg := _frage_und_erstelle(e, v, zugang, layout, vorschau, ja, frisch, pruefen):
        _pruefhinweis(erg.werk)


@app.command()
@meldet
def folien(
    wunsch: Annotated[str, typer.Argument(help="Worum geht es in der Stunde? Bitte keine Angaben über Schülerinnen und Schüler.")],
    fach: Fach,
    klasse: Klasse = "",
    niveaus: Annotated[str, typer.Option("--niveau", "-n", help="z. B. GME oder G")] = "GME",
    anzahl: Annotated[int, typer.Option("--anzahl", "-a", min=4, max=15, help="ohne Titel- und Lösungsfolien")] = 8,
    vorlagen: Annotated[int, typer.Option(min=0, max=10, help="höchstens so viele Aufgaben automatisch als Vorlage verwenden")] = 3,
    aufgabe: Annotated[list[int] | None, typer.Option(help="bestimmte Aufgabe aus der Sammlung verwenden (Nummer, mehrfach möglich)")] = None,
    standard: Annotated[list[str] | None, typer.Option(help="bestimmten Standard verwenden, z. B. \"3.1.1 (16)\" (mehrfach möglich)")] = None,
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
    pruefen: Pruefen = None,
):
    """Folien für eine Unterrichtsstunde erzeugen, als PowerPoint und PDF."""
    e = ein.lade()
    a = _auftrag(wunsch=wunsch, niveau=niveaus)
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    v = erzeugen.plane(e, zugang, a.wunsch, fach=fach, klasse=klasse, niveaus=auftrag.lies_niveaus(a.niveau), anzahl=anzahl,
                       vorlagen=vorlagen, aufgaben=aufgabe or None, standards=standard or None, art=FOLIEN)
    if erg := _frage_und_erstelle(e, v, zugang, None, vorschau, ja, frisch, pruefen):
        _folienhinweis(erg.werk)


@app.command("stunde")
@meldet
def ganze_stunde(
    wunsch: Annotated[str, typer.Argument(help="Worum geht es in der Stunde? Bitte keine Angaben über Schülerinnen und Schüler.")],
    fach: Fach,
    klasse: Klasse = "",
    niveaus: Annotated[str, typer.Option("--niveau", "-n", help="z. B. GME oder G")] = "GME",
    zeichnungen: Annotated[bool, typer.Option("--zeichnungen", help="die KI darf auf den Blättern zeichnen lassen")] = False,
    layout: Annotated[str | None, typer.Option("--layout", "-l")] = None,
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
    pruefen: Pruefen = None,
):
    """Folien, Arbeitsblatt und Hausaufgabe zu einem Thema erzeugen."""
    e = ein.lade()
    a = _auftrag(wunsch=wunsch, niveau=niveaus)
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    s = stunde.plane(e, zugang, a.wunsch, fach=fach, klasse=klasse, niveaus=auftrag.lies_niveaus(a.niveau), zeichnungen=zeichnungen,
                     pruefen=e.pruefen if pruefen is None else pruefen)
    typer.echo(txt("Etwa {kosten}, höchstens {hoechstens} ({id} über {name})", kosten=geld(s.kosten), hoechstens=geld(s.kosten_max), id=s.folien.modell.id, name=zugang.name))
    if vorschau:
        for v in s.teile:
            typer.echo(f"\n{v.anfrage}")
        return
    if not ja and not typer.confirm(txt("Senden?"), default=True):
        typer.echo(txt("Nicht gesendet."))
        return
    r = stunde.erstelle(e, s, zugang, layout, frisch)
    for ordner in r.ordner:
        typer.secho(txt("Fertig: {ordner}", ordner=ordner), fg="green")
    typer.echo(txt("Kosten: {etwa}{kosten}", etwa="", kosten=geld(r.kosten)))
    for h in r.hinweise:
        typer.secho(h, fg="yellow")


@app.command()
@meldet
def los(
    ordner: Annotated[Path, typer.Argument(help="Ordner mit Arbeitsblättern und einer uebung.toml")] = Path("."),
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfragen nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
    pruefen: Pruefen = None,
):
    """Einen Ordner einlesen und alle Blätter aus seiner uebung.toml erzeugen."""
    e = ein.lade()
    ordner = ordner.expanduser().resolve()
    datei = ordner / auftrag.NAME
    if not datei.is_file():
        raise Fehler(txt("In {ordner} gibt es keine {NAME}. Mit „uebung vorbereiten ORDNER“ legst du eine an.", ordner=ordner, NAME=auftrag.NAME))
    a = auftrag.lies(datei)
    if not a.blatt:
        raise Fehler(txt("In {datei} steht kein Abschnitt [[blatt]] mit einem Wunsch.", datei=datei))
    blaetter = [b.model_copy(update={"fach": b.fach or a.fach, "klasse": b.klasse or a.klasse}) for b in a.blatt]
    if any(not b.fach for b in blaetter):
        raise Fehler(txt("In {datei} fehlt das Fach.", datei=datei))
    _zeige_bericht(dienst.lies_ein(e, [ordner], fortschritt=_zeige_fortschritt))
    misslungen = 0
    for i, b in enumerate(blaetter, 1):
        typer.secho(txt("\nBlatt {i} von {gesamt}: {wunsch}", i=i, gesamt=len(blaetter), wunsch=b.wunsch), bold=True, fg="cyan")
        try:
            _ein_blatt(e, b, None, vorschau, ja, frisch, pruefen)
        except Fehler as x:
            # Ein Problem bei einem Blatt soll die übrigen nicht verhindern.
            typer.secho(str(x), fg="red", err=True)
            misslungen += 1
    if misslungen:
        raise typer.Exit(1)


@app.command()
@meldet
def vorbereiten(ordner: Annotated[Path, typer.Argument()] = Path(".")):
    """Eine uebung.toml zum Ausfüllen in einen Ordner legen."""
    datei = ordner.expanduser() / auftrag.NAME
    if not datei.parent.is_dir():
        raise Fehler(txt("Den Ordner {parent} gibt es nicht.", parent=datei.parent))
    try:
        with datei.open("x", encoding="utf-8") as f:
            f.write(auftrag.VORLAGE)
    except FileExistsError:
        raise Fehler(txt("{datei} gibt es schon.", datei=datei)) from None
    typer.echo(txt("Angelegt: {datei}\nDatei ausfüllen, dann: uebung los {ordner}", datei=datei, ordner=ordner))


@app.command()
@meldet
def bild(
    ordner: Annotated[Path, typer.Argument(help="Ordner eines Arbeitsblatts oder einer Klassenarbeit")],
    aufgabe: Annotated[int, typer.Argument(help="Nummer der Aufgabe auf dem Blatt")],
    datei: Annotated[Path | None, typer.Argument(help="Bilddatei; ohne Angabe wird das Bild entfernt")] = None,
):
    """Ein Bild bei einer Aufgabe einfügen oder entfernen. Kostet nichts."""
    dienst.setze_bild(ein.lade(), ordner, aufgabe, datei)
    typer.echo(txt("Gespeichert und PDFs neu gesetzt."))


def _leite_ab(ordner: Path, was: str, vorschau: bool, ja: bool) -> None:
    e = ein.lade()
    zugang = dienst.zugang(e, mit_schluessel=not vorschau)
    v = ableiten.plane(e, zugang, ordner, was)
    for h in v.hinweise:
        typer.secho(h, fg="yellow")
    typer.echo(txt("Etwa {kosten}, höchstens {hoechstens} ({id} über {name})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.modell.id, name=zugang.name))
    if vorschau:
        typer.echo(f"\n{v.art.regeln}\n\n{v.anfrage}")
        return
    if not ja and not typer.confirm(txt("Senden?"), default=True):
        typer.echo(txt("Nicht gesendet."))
        return
    r = ableiten.erzeuge(e, v, zugang)
    typer.secho(txt("Fertig: {ordner}", ordner=r.ordner), fg="green")
    typer.echo(txt("Kosten: {etwa}{kosten}", etwa=txt("etwa ") if r.geschaetzt else "", kosten=geld(r.kosten)))
    for h in r.hinweise:
        typer.secho(h, fg="yellow")
    _pruefhinweis(r.werk)


FertigerOrdner = Annotated[Path, typer.Argument(help="Ordner eines Arbeitsblatts oder einer Klassenarbeit")]
Vorschau = Annotated[bool, typer.Option("--vorschau", help="Anfrage nur zeigen, nichts senden")]
Ja = Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")]


@app.command()
@meldet
def variante(ordner: FertigerOrdner, nachschrieb: Annotated[bool, typer.Option("--nachschrieb", help="Fassung zum Nachschreiben statt Gruppe B")] = False,
             vorschau: Vorschau = False, ja: Ja = False):
    """Dieselbe Arbeit mit anderen Zahlen: Gruppe B oder eine Nachschreibarbeit."""
    _leite_ab(ordner, "nachschrieb" if nachschrieb else "gruppe", vorschau, ja)


@app.command()
@meldet
def ueben(ordner: FertigerOrdner, vorschau: Vorschau = False, ja: Ja = False):
    """Ein Übungsblatt mit Checkliste zur Vorbereitung auf eine Arbeit."""
    _leite_ab(ordner, "ueben", vorschau, ja)


@app.command()
@meldet
def sprache(ordner: FertigerOrdner,
            einfach: Annotated[bool, typer.Option("--einfach/--nicht-einfach", help="Texte in einfacher Sprache")] = True,
            woerter: Annotated[bool, typer.Option("--woerter/--keine-woerter", help="Liste schwieriger Wörter")] = True,
            vorschau: Vorschau = False, ja: Ja = False):
    """Eine Fassung in einfacher Sprache und mit Wortliste."""
    if not einfach and not woerter:
        raise Fehler(txt("Bitte einfache Sprache, Wortliste oder beides wählen."))
    _leite_ab(ordner, "+".join(w for w, an in (("einfach", einfach), ("woerter", woerter)) if an), vorschau, ja)


@app.command()
@meldet
def word(ordner: FertigerOrdner):
    """Ein Arbeitsblatt oder eine Klassenarbeit als Word-Dateien speichern. Kostet nichts."""
    for p in dienst.speichere_word(ordner):
        typer.echo(p)


def _pruefhinweis(b: Blatt) -> None:
    if b.arbeit:
        typer.echo(punktezeile(b))
    for f in satz.falsche_ergebnisse(b):
        typer.secho(txt("Ergebnis stimmt nicht: {f}", f=f), fg="red")
    typer.echo(txt("Bitte alle Aufgaben und Lösungen vor dem Einsatz prüfen. Ändern: blatt.json bearbeiten, dann „uebung pdf ORDNER“."))


def _folienhinweis(s: Foliensatz) -> None:
    for f in folienseiten.falsche_ergebnisse(s):
        typer.secho(txt("Ergebnis stimmt nicht: {f}", f=f), fg="red")
    typer.echo(txt("Bitte alle Folien vor dem Einsatz prüfen. Ändern: in PowerPoint oder im Fenster der App."))


@app.command()
@meldet
def pdf(ordner: Annotated[Path, typer.Argument(help="Ordner eines Arbeitsblatts, einer Klassenarbeit oder von Folien")], layout: Annotated[str | None, typer.Option("--layout", "-l")] = None):
    """PDFs neu setzen, zum Beispiel nach Änderungen oder mit einem anderen Layout. Kostet nichts."""
    e = ein.lade()
    if (ordner / erzeugen.FOLIENDATEI).is_file():
        s = erzeugen.lies_folien(ordner / erzeugen.FOLIENDATEI)
        typer.echo(dienst.speichere_folien(ordner, s))
        typer.echo(ordner / "Folien.pdf")
        _folienhinweis(s)
        return
    datei = ordner / erzeugen.BLATTDATEI if ordner.is_dir() else ordner
    b = erzeugen.lies_blatt(datei)
    for p in satz.setze(b, datei.parent, e.pfad, layout or e.layout):
        typer.echo(p)
    _pruefhinweis(b)


# --- Bildungsplan ---

@app.command()
@meldet
def start(browser: Annotated[bool, typer.Option("--browser", help="im Browser statt in einem eigenen Fenster")] = False):
    """Die grafische Oberfläche öffnen."""
    from .gui import starte

    starte(fenster=not browser)


@plan_app.command("faecher")
@meldet
def plan_faecher():
    """Alle Fächer der Sekundarstufe I mit Kürzel und Fassung."""
    for f in dienst.faecher():
        typer.echo(f"{f.code:<8} {f.version:<6} {f.fach}" + ("" if f.lesbar else txt("  (nur als PDF, nicht ladbar)")))


@plan_app.command("laden")
@meldet
def plan_laden(kuerzel: str, fassung: Annotated[str | None, typer.Option(help="z. B. V2")] = None):
    """Einen Fachplan laden, z. B. „uebung plan laden M --fassung V2“."""
    passend = [f for f in dienst.faecher() if f.code == kuerzel.upper() and fassung in (None, f.version)]
    if not passend:
        raise Fehler(txt("„{kuerzel}“ wurde nicht gefunden. „uebung plan faecher“ zeigt alle Kürzel.", kuerzel=kuerzel))
    if len(passend) > 1:
        raise Fehler(txt("Von {fach} gibt es mehrere Fassungen: {fassungen}. Bitte eine mit --fassung wählen.", fach=passend[0].fach, fassungen=', '.join(f.version for f in passend)))
    p = dienst.lade_plan(ein.lade(), passend[0], _zeige_fortschritt)
    _zeige_fortschritt("")
    typer.secho(txt("{fach} ({version}): {zahl} Standards geladen.", fach=p.fach, version=p.version, zahl=sum(len(b.standards) for b in p.bereiche)), fg="green")
    for m in p.meldungen:
        typer.secho(f"  {m.ort}: {m.text}", fg="yellow")


@plan_app.command("suchen")
@meldet
def plan_suchen(suche: str, fach: Fach, klasse: Klasse = ""):
    """Standards zu einem Thema finden."""
    e = ein.lade()
    plan = bildungsplan.waehle_plan(bildungsplan.lade(e.pfad), fach)
    treffer = bildungsplan.finde_standards(plan, suche, klasse, list(NIVEAUS), 10, erzeugen.bedeutung(e))
    if not treffer:
        typer.echo(txt("Nichts gefunden."))
    for b in treffer:
        typer.secho(b.bezug, bold=True)
        for n, t in b.texte.items():
            typer.echo(f"  {n}: {t}")


# --- Layouts ---

@layout_app.command("neu")
@meldet
def layout_neu(name: str):
    """Ein eigenes Layout anlegen, als Kopie des Standards."""
    typer.echo(txt("Angelegt: {ordner}\nDas Aussehen steht in {HAUPTDATEI}.", ordner=satz.neues_layout(ein.lade().pfad, name), HAUPTDATEI=satz.HAUPTDATEI))


@layout_app.command("liste")
@meldet
def layout_liste():
    """Vorhandene Layouts zeigen."""
    for name in satz.layouts(ein.lade().pfad):
        typer.echo(name)


# --- Einstellungen ---

@app.command()
@meldet
def schluessel(anbieter: Anbieter):
    """API-Schlüssel im Schlüsselbund speichern. Die Eingabe bleibt unsichtbar."""
    ein.speichere_schluessel(anbieter, typer.prompt(txt("Schlüssel"), hide_input=True))
    typer.echo(txt("Gespeichert."))


@app.command()
@meldet
def modelle(filter_: Annotated[str, typer.Argument(metavar="FILTER")] = ""):
    """Verfügbare Modelle mit Preis, günstigste zuerst."""
    for m in [m for m in dienst.zugang(ein.lade(), mit_schluessel=False).modelle() if filter_.lower() in m.id.lower()][:40]:
        typer.echo(txt("{id:<50} {ein:>7.2f} $ / {aus:>7.2f} $ je Million Token", id=m.id, ein=m.preis_ein * 1e6, aus=m.preis_aus * 1e6))


@app.command()
@meldet
def einstellen(
    ordner: Annotated[Path | None, typer.Option(help="Ordner für Bildungspläne, Layouts und Arbeitsblätter")] = None,
    anbieter: Annotated[Anbieter | None, typer.Option()] = None,
    modell: Annotated[str | None, typer.Option(help="Modell für den gewählten Anbieter")] = None,
    pruefmodell: Annotated[str | None, typer.Option(help="Modell für die KI-Prüfung beim gewählten Anbieter; \"\" nimmt dasselbe wie zum Erzeugen")] = None,
    limit: Annotated[float | None, typer.Option(min=0, help="höchstens so viele US-Dollar im Monat")] = None,
    layout: Annotated[str | None, typer.Option()] = None,
    notenschluessel: Annotated[str | None, typer.Option(help="ab so viel Prozent gibt es in neuen Klassenarbeiten die Noten 1 bis 5, z. B. \"90, 70, 50, 30, 10\"; \"\" heißt ohne Noten")] = None,
    sprache: Annotated[Literal["de", "en"] | None, typer.Option(help="Sprache der App: de oder en")] = None,
    suche: Annotated[Literal["wort", "lokal"] | None, typer.Option(help="wort: nur gleiche Wörter; lokal: auch nach Bedeutung, mit einem Sprachmodell auf diesem Computer (lädt einmal etwa 210 MB)")] = None,
    pruefen: Annotated[bool | None, typer.Option("--pruefen/--nicht-pruefen", help="neue Arbeitsblätter, Klassenarbeiten und Folien immer von der KI prüfen lassen")] = None,
):
    """Einstellungen zeigen oder ändern."""
    e = ein.lade()
    if ordner:
        e.ordner = str(ordner.expanduser().resolve())
    if anbieter:
        e.anbieter = anbieter
    if modell:
        setattr(e, f"modell_{e.anbieter}", modell)
    if pruefmodell is not None:
        setattr(e, f"pruefmodell_{e.anbieter}", pruefmodell.strip())
    if limit is not None:
        e.limit = limit
    if layout:
        dienst.pruefe_layout(e, layout)
        e.layout = layout
    if notenschluessel is not None:
        e.notenschluessel = lies_schluessel(notenschluessel)
    if sprache:
        e.sprache = sprache
        setze_sprache(sprache)
    if pruefen is not None:
        e.pruefen = pruefen
    ein.speichere(e)
    if suche:
        e = dienst.stelle_suche_ein(e, suche, _zeige_fortschritt)
        _zeige_fortschritt("")
    summe, anfragen = ein.kosten_monat()
    typer.echo(txt("Ordner:   {pfad}\nAnbieter: {anbieter}\nModell:   {modell}\nLayout:   {layout}\nNoten:    {noten}\nSuche:    {suche}\nPrüfung:  {pruefen}, Modell {pruefmodell}\nGrenze:   {limit:.2f} $ im Monat, verbraucht {kosten} in {anfragen} Anfragen", pfad=e.pfad, anbieter=e.anbieter, modell=e.modell, layout=e.layout, noten=txt("ab {werte} Prozent", werte=zeige_schluessel(e.notenschluessel)) if e.notenschluessel else txt("keine"), suche=e.suche, pruefen=txt("an") if e.pruefen else txt("aus"), pruefmodell=e.pruefmodell, limit=e.limit, kosten=geld(summe), anfragen=anfragen))
