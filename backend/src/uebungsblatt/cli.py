"""Kommandozeile. Enthält nur Ein- und Ausgabe; eine spätere Oberfläche nutzt dieselben Funktionen."""

import functools
from pathlib import Path
from typing import Annotated

import httpx
import typer
from pydantic import ValidationError

from . import auftrag, bildungsplan, erzeugen, satz
from . import einstellungen as ein
from .ki import Zugang
from .modelle import NIVEAUS, Anbieter, Blatt, Fehler, Herkunft

app = typer.Typer(help="Neue Arbeitsblätter aus eigenen Arbeitsblättern und dem Bildungsplan.", no_args_is_help=True, pretty_exceptions_enable=False, add_completion=False)
plan_app = typer.Typer(help="Bildungspläne laden und durchsuchen.", no_args_is_help=True)
layout_app = typer.Typer(help="Eigene Layouts für die PDFs.", no_args_is_help=True)
app.add_typer(plan_app, name="plan")
app.add_typer(layout_app, name="layout")

Fach = Annotated[str, typer.Option("--fach", "-f", help="Kürzel oder Name, z. B. M oder Mathematik")]
Klasse = Annotated[str, typer.Option("--klasse", "-k", help="Klassenstufe, z. B. 6")]


def meldet(f):
    """Bekannte Probleme als einen Satz ausgeben statt als Programmfehler."""

    @functools.wraps(f)
    def huelle(*a, **k):
        try:
            return f(*a, **k)
        except Fehler as e:
            typer.secho(str(e), fg="red", err=True)
            raise typer.Exit(1) from None

    return huelle


def geld(x: float) -> str:
    return f"{x * 100:.2g} US-Cent".replace(".", ",") if x < 1 else f"{x:.2f} $".replace(".", ",")


@app.command()
@meldet
def einlesen(
    pfade: Annotated[list[Path], typer.Argument(help="Dateien oder Ordner: pdf, docx, doc, pptx, ppt, md, txt")],
    herkunft: Annotated[Herkunft | None, typer.Option(help="eigen = selbst erstellt, offen = freie Lizenz, verlag = bleibt auf diesem Computer")] = None,
    fach: Annotated[str | None, typer.Option("--fach", "-f")] = None,
    klasse: Annotated[str | None, typer.Option("--klasse", "-k")] = None,
):
    """Arbeitsblätter in die Sammlung aufnehmen oder aktualisieren."""
    b = erzeugen.sammlung(ein.lade()).einlesen(pfade, herkunft, fach, klasse)
    _zeige_bericht(b)


def _zeige_bericht(b) -> None:
    typer.echo(f"{b.neu} Dateien gelesen, {b.aufgaben} Aufgaben gefunden, {b.unveraendert} Dateien unverändert.")
    for pfad, text in b.fehler:
        typer.secho(f"  {pfad.name}: {text}", fg="yellow")
    if b.neu and b.ohne_herkunft:
        typer.echo("Ohne --herkunft gelten neue Dateien als Verlagsmaterial und werden nie an die KI gesendet.\nFür eigenes Material „--herkunft eigen“ angeben oder herkunft in uebung.toml eintragen.")


@app.command()
@meldet
def sammlung(suche: Annotated[str, typer.Argument(help="Suchbegriff; leer zeigt alles")] = "", fach: Fach = "", klasse: Klasse = "",
             alles: Annotated[bool, typer.Option("--text", help="ganzen Text zeigen")] = False):
    """Aufgaben in der Sammlung suchen."""
    s = erzeugen.sammlung(ein.lade())
    treffer = s.suche(suche, fach, klasse) if suche else s.alle(fach, klasse)
    if not treffer:
        typer.echo("Nichts gefunden.")
    for t in treffer[:30]:
        typer.echo(f"{t.id:>5}  {t.titel}  [{t.pfad.name}, {t.herkunft}]")
        if alles:
            typer.echo("       " + t.text.replace("\n", "\n       ") + "\n")
    if len(treffer) > 30:
        typer.echo(f"… und {len(treffer) - 30} weitere")


@app.command()
@meldet
def entfernen(pfad: Path):
    """Datei oder Ordner aus der Sammlung nehmen. Die Dateien selbst bleiben."""
    typer.echo(f"{erzeugen.sammlung(ein.lade()).entfernen(pfad)} Dateien aus der Sammlung entfernt.")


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
):
    """Ein neues Arbeitsblatt erzeugen."""
    e = ein.lade()
    a = _auftrag(wunsch=wunsch, fach=fach, klasse=klasse, niveau=niveaus, anzahl=anzahl, vorlagen=vorlagen, standards=standard, layout=layout)
    _ein_blatt(e, a, aufgabe, vorschau, ja, frisch)


def _auftrag(**felder) -> auftrag.BlattAuftrag:
    try:
        return auftrag.BlattAuftrag(**felder)
    except ValidationError as x:
        raise Fehler(x.errors()[0]["msg"].removeprefix("Value error, ")) from None


def _ein_blatt(e: ein.Einstellungen, a: auftrag.BlattAuftrag, aufgabe: list[int] | None, vorschau: bool, ja: bool, frisch: bool) -> None:
    layout = a.layout or e.layout
    if layout not in satz.layouts(e.pfad):
        raise Fehler(f"Das Layout „{layout}“ gibt es nicht. Vorhanden: {', '.join(satz.layouts(e.pfad))}")
    zugang = Zugang(e.anbieter, "" if vorschau else ein.schluessel(e.anbieter))
    v = erzeugen.plane(e, zugang, a.wunsch, fach=a.fach or "", klasse=a.klasse or "", niveaus=auftrag.lies_niveaus(a.niveau), anzahl=a.anzahl,
                      vorlagen=a.vorlagen, aufgaben=aufgabe, standards=a.standards)

    typer.secho("Standards", bold=True)
    for s in v.inhalt.standards:
        typer.echo(f"  {s.bezug}  {next(iter(s.texte.values()))}")
    if not v.inhalt.standards:
        typer.echo("  keine gefunden. Mit --standard kannst du einen nennen, mit „uebung plan laden“ einen Plan laden.")
    typer.secho("Vorlagen", bold=True)
    for t in v.vorlagen:
        typer.echo(f"  {t.id}  {t.titel}  [{t.pfad.name}]")
    if not v.vorlagen:
        typer.echo("  keine passenden eigenen Aufgaben gefunden")
    if v.verlag:
        typer.echo(f"  ({v.verlag} passende Aufgaben sind Verlagsmaterial und wurden ausgelassen)")
    typer.echo(f"Etwa {geld(v.kosten)}, höchstens {geld(v.kosten_max)} ({v.modell.id} über {zugang.name})")
    if vorschau:
        typer.echo("\n" + v.anfrage)
        return
    if not ja and not typer.confirm("Senden?", default=True):
        typer.echo("Nicht gesendet.")
        return

    erg = erzeugen.erzeuge(v, zugang, e.limit, frisch)
    ordner = erzeugen.lege_ab(erg.blatt, e.pfad)
    satz.setze(erg.blatt, ordner, e.pfad, layout)
    typer.secho(f"Fertig: {ordner}", fg="green")
    typer.echo("Aus dem Speicher, ohne neue Kosten. Mit --frisch entsteht ein neues Blatt." if erg.aus_speicher else f"Kosten: {'etwa ' if erg.geschaetzt else ''}{geld(erg.kosten)}")
    if erg.fehlend:
        typer.secho(f"{erg.fehlend} Aufgaben waren unvollständig und fehlen.", fg="yellow")
    _pruefhinweis(erg.blatt)


@app.command()
@meldet
def los(
    ordner: Annotated[Path, typer.Argument(help="Ordner mit Arbeitsblättern und einer uebung.toml")] = Path("."),
    vorschau: Annotated[bool, typer.Option("--vorschau", help="Anfragen nur zeigen, nichts senden")] = False,
    ja: Annotated[bool, typer.Option("--ja", "-j", help="ohne Rückfrage senden")] = False,
    frisch: Annotated[bool, typer.Option("--frisch", help="auch bei gleicher Anfrage neu erzeugen")] = False,
):
    """Einen Ordner einlesen und alle Blätter aus seiner uebung.toml erzeugen."""
    e = ein.lade()
    ordner = ordner.expanduser().resolve()
    datei = ordner / auftrag.NAME
    if not datei.is_file():
        raise Fehler(f"In {ordner} gibt es keine {auftrag.NAME}. Mit „uebung vorbereiten ORDNER“ legst du eine an.")
    a = auftrag.lies(datei)
    if not a.blatt:
        raise Fehler(f"In {datei} steht kein Abschnitt [[blatt]] mit einem Wunsch.")
    blaetter = [b.model_copy(update={"fach": b.fach or a.fach, "klasse": b.klasse or a.klasse}) for b in a.blatt]
    if any(not b.fach for b in blaetter):
        raise Fehler(f"In {datei} fehlt das Fach.")
    _zeige_bericht(erzeugen.sammlung(e).einlesen([ordner], None, None, None))
    misslungen = 0
    for i, b in enumerate(blaetter, 1):
        typer.secho(f"\nBlatt {i} von {len(blaetter)}: {b.wunsch}", bold=True, fg="cyan")
        try:
            _ein_blatt(e, b, None, vorschau, ja, frisch)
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
        raise Fehler(f"Den Ordner {datei.parent} gibt es nicht.")
    try:
        with datei.open("x", encoding="utf-8") as f:
            f.write(auftrag.VORLAGE)
    except FileExistsError:
        raise Fehler(f"{datei} gibt es schon.") from None
    typer.echo(f"Angelegt: {datei}\nDatei ausfüllen, dann: uebung los {ordner}")


def _pruefhinweis(b: Blatt) -> None:
    falsch = [f"Aufgabe {i}, Niveau {n}, {chr(96 + k)})" for i, a in enumerate(b.aufgaben, 1) for n, t in a.niveaus.items()
              for k, item in enumerate(t.items, 1) if satz.nachrechnen(item.f, item.l) is False]
    for f in falsch:
        typer.secho(f"Ergebnis stimmt nicht: {f}", fg="red")
    typer.echo("Bitte alle Aufgaben und Lösungen vor dem Einsatz prüfen. Ändern: blatt.json bearbeiten, dann „uebung pdf ORDNER“.")


@app.command()
@meldet
def pdf(ordner: Annotated[Path, typer.Argument(help="Ordner eines Arbeitsblatts")], layout: Annotated[str | None, typer.Option("--layout", "-l")] = None):
    """PDFs neu setzen, zum Beispiel nach Änderungen oder mit einem anderen Layout. Kostet nichts."""
    e = ein.lade()
    datei = ordner / "blatt.json" if ordner.is_dir() else ordner
    try:
        b = Blatt.model_validate_json(datei.read_text("utf-8"))
    except OSError:
        raise Fehler(f"{datei} gibt es nicht.") from None
    except ValidationError as x:
        f = x.errors()[0]
        raise Fehler(f"{datei} ist fehlerhaft bei {' > '.join(map(str, f['loc'])) or 'JSON'}: {f['msg']}") from None
    if any(n not in a.niveaus for a in b.aufgaben for n in b.niveaus):
        raise Fehler(f"In {datei} fehlt bei einer Aufgabe ein Niveau.")
    for p in satz.setze(b, datei.parent, e.pfad, layout or e.layout):
        typer.echo(p)
    _pruefhinweis(b)


# --- Bildungsplan ---

def _laden():
    http = httpx.Client(timeout=30, follow_redirects=True)

    def laden(url: str) -> str:
        try:
            r = http.get(url)
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise Fehler("bildungsplaene-bw.de ist nicht erreichbar.") from e
        return r.text

    return laden


@plan_app.command("faecher")
@meldet
def plan_faecher():
    """Alle Fächer der Sekundarstufe I mit Kürzel und Fassung."""
    for f in bildungsplan.lies_faecher(_laden()(bildungsplan.LISTE)):
        typer.echo(f"{f.code:<8} {f.version:<6} {f.fach}" + ("" if f.lesbar else "  (nur als PDF, nicht ladbar)"))


@plan_app.command("laden")
@meldet
def plan_laden(kuerzel: str, fassung: Annotated[str | None, typer.Option(help="z. B. V2")] = None):
    """Einen Fachplan laden, z. B. „uebung plan laden M --fassung V2“."""
    laden = _laden()
    passend = [f for f in bildungsplan.lies_faecher(laden(bildungsplan.LISTE)) if f.code == kuerzel.upper() and fassung in (None, f.version)]
    if not passend:
        raise Fehler(f"„{kuerzel}“ wurde nicht gefunden. „uebung plan faecher“ zeigt alle Kürzel.")
    if len(passend) > 1:
        raise Fehler(f"Von {passend[0].fach} gibt es mehrere Fassungen: {', '.join(f.version for f in passend)}. Bitte eine mit --fassung wählen.")
    p = bildungsplan.importiere(passend[0], laden)
    bildungsplan.speichere(p, ein.lade().pfad)
    typer.secho(f"{p.fach} ({p.version}): {sum(len(b.standards) for b in p.bereiche)} Standards geladen.", fg="green")
    for m in p.meldungen:
        typer.secho(f"  {m.ort}: {m.text}", fg="yellow")


@plan_app.command("suchen")
@meldet
def plan_suchen(suche: str, fach: Fach, klasse: Klasse = ""):
    """Standards zu einem Thema finden."""
    plan = bildungsplan.waehle_plan(bildungsplan.lade(ein.lade().pfad), fach)
    treffer = bildungsplan.finde_standards(plan, suche, klasse, list(NIVEAUS), 10)
    if not treffer:
        typer.echo("Nichts gefunden.")
    for b in treffer:
        typer.secho(b.bezug, bold=True)
        for n, t in b.texte.items():
            typer.echo(f"  {n}: {t}")


# --- Layouts ---

@layout_app.command("neu")
@meldet
def layout_neu(name: str):
    """Ein eigenes Layout anlegen, als Kopie des Standards."""
    typer.echo(f"Angelegt: {satz.neues_layout(ein.lade().pfad, name)}\nDas Aussehen steht in {satz.HAUPTDATEI}.")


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
    ein.speichere_schluessel(anbieter, typer.prompt("Schlüssel", hide_input=True))
    typer.echo("Gespeichert.")


@app.command()
@meldet
def modelle(filter_: Annotated[str, typer.Argument(metavar="FILTER")] = ""):
    """Verfügbare Modelle mit Preis, günstigste zuerst."""
    for m in [m for m in Zugang(ein.lade().anbieter).modelle() if filter_.lower() in m.id.lower()][:40]:
        typer.echo(f"{m.id:<50} {m.preis_ein * 1e6:>7.2f} $ / {m.preis_aus * 1e6:>7.2f} $ je Million Token")


@app.command()
@meldet
def einstellen(
    ordner: Annotated[Path | None, typer.Option(help="Ordner für Bildungspläne, Layouts und Arbeitsblätter")] = None,
    anbieter: Annotated[Anbieter | None, typer.Option()] = None,
    modell: Annotated[str | None, typer.Option(help="Modell für den gewählten Anbieter")] = None,
    limit: Annotated[float | None, typer.Option(min=0, help="höchstens so viele US-Dollar im Monat")] = None,
    layout: Annotated[str | None, typer.Option()] = None,
):
    """Einstellungen zeigen oder ändern."""
    e = ein.lade()
    if ordner:
        e.ordner = str(ordner.expanduser().resolve())
    if anbieter:
        e.anbieter = anbieter
    if modell:
        setattr(e, f"modell_{e.anbieter}", modell)
    if limit is not None:
        e.limit = limit
    if layout:
        if layout not in satz.layouts(e.pfad):
            raise Fehler(f"Das Layout „{layout}“ gibt es nicht.")
        e.layout = layout
    ein.speichere(e)
    summe, anfragen = ein.kosten_monat()
    typer.echo(f"Ordner:   {e.pfad}\nAnbieter: {e.anbieter}\nModell:   {e.modell}\nLayout:   {e.layout}\nGrenze:   {e.limit:.2f} $ im Monat, verbraucht {geld(summe)} in {anfragen} Anfragen")
