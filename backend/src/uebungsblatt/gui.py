"""Grafische Oberfläche in einem eigenen Fenster. Enthält nur Anzeige und Eingabe; die Abläufe stehen in dienst.py."""

import base64
import secrets
from collections.abc import Awaitable, Callable
from functools import partial
from pathlib import Path

import typer
from nicegui import app, native, run, ui
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import ableiten, bilder, bildungsplan, dienst, erzeugen, folien, pruefung, satz, stunde
from . import einstellungen as ein
from .arbeit import lies_schluessel, punktezeile, zeige_schluessel
from .ki import ANBIETER, BLATT, FOLIEN, KLASSENARBEIT, Zugang
from .modelle import NIVEAUS, Anbieter, Arbeit, Aufgabe, Befund, Blatt, Fehler, Folie, Foliensatz, Item
from .praesentation import klartext
from .sammlung import Treffer
from .texte import SPRACHEN, geld, lesebericht, pruefpreis, setze_sprache, txt

GANZE_STUNDE = "stunde"
KLASSEN = ["5", "6", "7", "8", "9", "10"]
GRUEN = "#1d4a3a"


def niveaunamen() -> dict[str, str]:
    return {"G": txt("G grundlegend"), "M": txt("M mittel"), "E": txt("E erweitert")}


def schluesselhilfe() -> str:
    return txt("Ab so viel Prozent der Punkte gibt es die Noten 1 bis 5. Leer heißt: ohne Noten.")


def starte(fenster: bool = True) -> None:
    # Die Oberfläche läuft über eine Adresse auf diesem Computer. Der Zufallsschlüssel sorgt dafür,
    # dass nur das eigene Fenster sie öffnen kann und keine Webseite und kein anderes Programm.
    schluessel = secrets.token_urlsafe(24)
    port = native.find_open_port()
    richte_ein(schluessel)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
    adresse = f"/?k={schluessel}"
    if fenster:
        app.native.window_args.update(url=f"http://127.0.0.1:{port}{adresse}", min_size=(900, 600))
    ui.run(host="127.0.0.1", port=port, title="Übungsblatt", language="de", reload=False, native=fenster, window_size=(1240, 840) if fenster else None,
           show=False if fenster else adresse, show_welcome_message=not fenster)


def richte_ein(schluessel: str) -> None:
    @ui.page("/", title="Übungsblatt")
    def seite(k: str = "") -> None:
        if not secrets.compare_digest(k.encode(), schluessel.encode()):
            ui.label(txt("Bitte die App über „uebung start“ öffnen."))
            return
        e = ein.lade()
        setze_sprache(e.sprache)
        ui.context.client.page.language = {"de": "de", "en": "en-GB"}[e.sprache]
        Oberflaeche(e)


class Oberflaeche:
    def __init__(self, e: ein.Einstellungen) -> None:
        self.e = e
        self.zugaenge: dict[Anbieter, Zugang] = {}
        self.modelle_von: Anbieter | None = None
        self.vorhaben: erzeugen.Vorhaben | None = None
        self.stand = 0
        self.beschaeftigt = False
        self.ordner: Path | None = None
        self.eintraege: dict[str, bildungsplan.FachEintrag] = {}

        ui.colors(primary=GRUEN)
        ui.query("body").style("background: #f4f6f5")
        with ui.left_drawer(fixed=True, bordered=False).props("width=210").style(f"background: {GRUEN}"):
            ui.label("Übungsblatt").classes("text-white text-xl font-bold q-mb-md")
            with ui.tabs().props("vertical inline-label align=left indicator-color=transparent active-bg-color=white active-color=primary no-caps").classes("w-full text-white") as self.reiter:
                for name, titel, symbol in (("Neues Blatt", txt("Neues Blatt"), "add_circle_outline"), ("Arbeitsblätter", txt("Arbeitsblätter"), "description"), ("Sammlung", txt("Sammlung"), "folder_open"), ("Einstellungen", txt("Einstellungen"), "settings")):
                    ui.tab(name, label=titel, icon=symbol).classes("justify-start rounded")
        with ui.tab_panels(self.reiter, value="Neues Blatt", animated=False, keep_alive=True).classes("w-full bg-transparent").style("max-width: 1150px"):
            with ui.tab_panel("Neues Blatt"):
                self._neues_blatt()
            with ui.tab_panel("Arbeitsblätter"):
                self._arbeitsblaetter()
            with ui.tab_panel("Sammlung"):
                self._sammlung()
            with ui.tab_panel("Einstellungen"):
                self._einstellungen()
        # Erst beim Öffnen der Einstellungen laden: Der Start bleibt schnell und geht auch ohne Internet.
        self.reiter.on_value_change(lambda x: self._lade_modelle() if x.value == "Einstellungen" else None)

    def _zugang(self, anbieter: Anbieter) -> Zugang:
        """Immer derselbe Zugang je Anbieter, damit die Modellliste nur einmal geladen wird."""
        if anbieter not in self.zugaenge:
            self.zugaenge[anbieter] = dienst.zugang(self.e.model_copy(update={"anbieter": anbieter}), mit_schluessel=False)
        return self.zugaenge[anbieter]

    async def arbeite(self, knopf: ui.button, f: Callable[[], Awaitable[None]]) -> None:
        """Führt eine längere Arbeit aus: Knopf zeigt sie an, bekannte Probleme erscheinen als Satz."""
        if self.beschaeftigt:
            ui.notify(txt("Es läuft schon etwas. Bitte kurz warten."))
            return
        self.beschaeftigt = True
        knopf.props("loading")
        try:
            await f()
        except Fehler as x:
            melde_fehler(str(x))
        finally:
            self.beschaeftigt = False
            knopf.props(remove="loading")

    async def _mit_fortschritt(self, anzeige: ui.label, f: Callable, *werte):
        """Führt f nebenher aus und zeigt, wie weit es ist."""
        stand = {"text": ""}
        uhr = ui.timer(0.3, lambda: anzeige.set_text(stand["text"]))
        try:
            return await run.io_bound(f, *werte, lambda text: stand.update(text=text))
        finally:
            uhr.cancel()
            anzeige.set_text("")

    # --- Neues Blatt ---

    def _neues_blatt(self) -> None:
        self.neutitel = ui.label(txt("Neues Arbeitsblatt")).classes("text-2xl font-bold q-mb-sm")
        self.willkommen = ui.card().classes("w-full bg-amber-1")
        with self.willkommen:
            ui.label(txt("Lade zuerst unter Einstellungen einen Bildungsplan und trage deinen API-Schlüssel ein. Unter Sammlung liest du deine Arbeitsblätter ein."))
        with ui.card().classes("w-full"):
            self.art = ui.toggle({BLATT.name: txt("Arbeitsblatt"), KLASSENARBEIT.name: txt("Klassenarbeit"), FOLIEN.name: txt("Folien"), GANZE_STUNDE: txt("Ganze Stunde")}, value=BLATT.name, on_change=self._wechsle_art).props("no-caps")
            self.wunsch = ui.input(txt("Was soll entstehen?"), placeholder=txt("z. B. Bruchrechnung, Thema Fußball"), on_change=self._veraltet).classes("w-full text-lg").props("maxlength=1000")
            ui.label(txt("Bitte keine Namen oder andere Angaben über Schülerinnen und Schüler eintragen.")).classes("text-caption text-grey-7")
            with ui.row().classes("w-full items-center"):
                self.fach = ui.select({}, label=txt("Fach"), on_change=self._veraltet).classes("w-64")
                self.klasse = ui.select(KLASSEN, label=txt("Klasse"), clearable=True, on_change=self._veraltet).classes("w-28")
                self.anzahl = ui.number(txt("Aufgaben"), value=4, min=1, max=10, precision=0, on_change=self._veraltet).classes("w-28")
                self.niveaus = {n: ui.checkbox(name, value=True, on_change=self._veraltet) for n, name in niveaunamen().items()}
                self.zeichnungen = ui.checkbox(txt("Zeichnungen"), value=False, on_change=self._veraltet)
                with self.zeichnungen:
                    ui.tooltip(txt("Die KI darf Zahlenstrahl, Koordinatensystem, Figuren und Diagramme mit genauen Werten zeichnen lassen."))
            with ui.row().classes("w-full items-center") as self.rahmen:
                self.minuten = ui.number(txt("Arbeitszeit in Minuten"), value=45, min=10, max=240, precision=0, on_change=self._veraltet).classes("w-44")
                self.hilfsmittel = ui.input(txt("Hilfsmittel"), placeholder=txt("keine"), on_change=self._veraltet).classes("w-80").props("maxlength=200 stack-label")
            self.rahmen.visible = False
            self.anzahlhinweis = ui.label(txt("Titel- und Lösungsfolien kommen dazu.")).classes("text-caption text-grey-7")
            self.anzahlhinweis.visible = False
            self.stundenhinweis = ui.label(txt("Entsteht: Folien, ein Arbeitsblatt mit 4 Aufgaben und eine Hausaufgabe mit 2 Aufgaben.")).classes("text-caption text-grey-7")
            self.stundenhinweis.visible = False
            suchen = ui.button(txt("Passendes suchen"), icon="search", on_click=lambda: self.arbeite(suchen, self._suche)).props("no-caps")
            self.wunsch.on("keydown.enter", lambda: self.arbeite(suchen, self._suche))
        with ui.card().classes("w-full") as self.auswahl:
            ui.label(txt("Standards aus dem Bildungsplan")).classes("font-bold")
            self.standardliste = ui.column().classes("w-full gap-0")
            ui.label(txt("Vorlagen aus der Sammlung")).classes("font-bold q-mt-md")
            self.vorlagenliste = ui.column().classes("w-full gap-0")
            ui.separator()
            with ui.row().classes("items-center"):
                self.los = ui.button(txt("Arbeitsblatt erzeugen"), icon="auto_awesome", on_click=lambda: self.arbeite(self.los, self._erzeuge)).props("no-caps")
                self.kosten = ui.label()
            with ui.row().classes("items-center"):
                self.pruefwahl = ui.checkbox(txt("Danach von der KI prüfen lassen"), value=self.e.pruefen, on_change=self._waehle_pruefung)
                self.pruefkosten = ui.label().classes("text-caption text-grey-7")
            with ui.expansion(txt("Was wird gesendet?")).classes("w-full"):
                self.anfrage = ui.label().classes("whitespace-pre-wrap text-caption").mark("anfrage")
                self.pruefhinweis = ui.label(txt("Für die Prüfung werden danach das Ergebnis mit den Lösungen, die Standards, dein Wunsch und die Beschreibung aus den Einstellungen gesendet.")).classes("text-caption text-grey-7")
                self.pruefhinweis.bind_visibility_from(self.pruefwahl, "value")
        self.auswahl.visible = False
        self._zeige_faecher()

    def _waehle_pruefung(self) -> None:
        self.e = self.e.model_copy(update={"pruefen": self.pruefwahl.value})
        ein.speichere(self.e)
        self._zeige_pruefkosten()

    def _zeige_pruefkosten(self) -> None:
        v = self.vorhaben
        if isinstance(v, stunde.Stunde):
            # Der Gesamtpreis oben enthält die Prüfung schon.
            v.pruefen = self.pruefwahl.value
            self.pruefkosten.text = txt("Im Preis enthalten.") if v.pruefen else ""
            self.kosten.text = txt("Etwa {kosten}, höchstens {hoechstens} ({id})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.folien.modell.id)
            return
        self.pruefkosten.text = pruefpreis(v) if v and self.pruefwahl.value else ""

    def _wechsle_art(self) -> None:
        self._veraltet()
        neu = self.art.value == FOLIEN.name
        arbeit = self.art.value == KLASSENARBEIT.name
        ganz = self.art.value == GANZE_STUNDE
        self.anzahl.visible = not ganz
        self.stundenhinweis.visible = ganz
        self.neutitel.text = txt("Neue Folien") if neu else txt("Neue Klassenarbeit") if arbeit else txt("Neues Arbeitsblatt")
        self.anzahl.props(f'label="{txt("Folien") if neu else txt("Aufgaben")}"')
        self.anzahl.min, self.anzahl.max = (4, 15) if neu else (1, 10)
        self.anzahl.value = 8 if neu else 5 if arbeit else 4
        self.anzahlhinweis.visible = neu
        self.rahmen.visible = arbeit
        self.zeichnungen.visible = not neu
        if ganz:
            self.neutitel.text = txt("Neue Stunde")
        self.los.text = txt("Stunde erzeugen") if ganz else txt("Folien erzeugen") if neu else txt("Klassenarbeit erzeugen") if arbeit else txt("Arbeitsblatt erzeugen")

    def _zeige_faecher(self) -> None:
        plaene = bildungsplan.lade(self.e.pfad)
        optionen = {p.id: f"{p.fach} ({p.version})" for p in plaene}
        self.fach.set_options(optionen, value=self.fach.value if self.fach.value in optionen else next(iter(optionen)) if len(optionen) == 1 else None)
        self.willkommen.visible = not plaene

    def _angaben(self) -> dict:
        niveaus = [n for n in NIVEAUS if self.niveaus[n].value]
        if not (self.wunsch.value or "").strip():
            raise Fehler(txt("Bitte beschreibe kurz, was entstehen soll."))
        if not self.fach.value:
            raise Fehler(txt("Bitte ein Fach wählen. Bildungspläne lädst du unter Einstellungen."))
        if not niveaus:
            raise Fehler(txt("Bitte mindestens ein Niveau wählen."))
        ganz = self.art.value == GANZE_STUNDE
        art = next((a for a in (BLATT, KLASSENARBEIT, FOLIEN) if a.name == self.art.value), BLATT)
        if art is FOLIEN and not 4 <= (self.anzahl.value or 0) <= 15:
            raise Fehler(txt("Bitte 4 bis 15 Folien wählen."))
        if not ganz and art is not FOLIEN and not 1 <= (self.anzahl.value or 0) <= 10:
            raise Fehler(txt("Bitte 1 bis 10 Aufgaben wählen."))
        rahmen = {}
        if art is KLASSENARBEIT:
            if not 10 <= (self.minuten.value or 0) <= 240:
                raise Fehler(txt("Bitte eine Arbeitszeit von 10 bis 240 Minuten angeben."))
            rahmen = {"minuten": int(self.minuten.value), "hilfsmittel": (self.hilfsmittel.value or "").strip()}
        return {"art": art, "rahmen": rahmen, "wunsch": self.wunsch.value.strip(), "fach": self.fach.value, "klasse": self.klasse.value or "", "niveaus": niveaus, "anzahl": int(self.anzahl.value or 1), "ganz": ganz,
                "zeichnungen": art is not FOLIEN and self.zeichnungen.value}

    def _veraltet(self) -> None:
        """Nach jeder Änderung wird neu gesucht, damit nie etwas anderes gesendet wird als angezeigt."""
        self.stand += 1
        self.vorhaben = None
        if hasattr(self, "auswahl"):
            self.auswahl.visible = False

    async def _suche(self) -> None:
        a = self._angaben()
        self._veraltet()
        stand = self.stand
        standards, aufgaben = await run.io_bound(erzeugen.vorschlaege, self.e, a["wunsch"], fach=a["fach"], klasse=a["klasse"], niveaus=a["niveaus"])
        if stand != self.stand:
            return
        gewaehlt = {t.id for t in erzeugen.waehle_vorlagen(aufgaben, 3)}
        self.standardliste.clear()
        self.vorlagenliste.clear()
        with self.standardliste:
            self.standards = {b.bezug: ui.checkbox(f"{b.bezug}  {next(iter(b.texte.values()))}", value=i < 3, on_change=lambda: self._berechne(a)) for i, b in enumerate(standards)}
            if not standards:
                ui.label(txt("Keinen passenden Standard gefunden. Oft hilft ein genauerer Wunsch.")).classes("text-grey-7")
        self.vorlagen = {}
        self.bildwahl: dict[tuple[int, str], ui.input] = {}
        with self.vorlagenliste:
            for t in aufgaben:
                with ui.row().classes("w-full items-start no-wrap"):
                    box = ui.checkbox(t.titel, value=t.id in gewaehlt, on_change=lambda: self._berechne(a))
                    ui.label(t.pfad.name).classes("text-caption text-grey-7 q-mt-sm")
                    if t.ungeprueft:
                        ui.label(txt("Text erkannt, noch nicht geprüft")).classes("text-caption text-negative q-mt-sm")
                    with box:
                        ui.tooltip(t.text[:600]).classes("whitespace-pre-wrap text-body2")
                self.vorlagen[t.id] = box
                for name in t.bilder if a["art"] is not FOLIEN and not a["ganz"] else ():
                    with ui.row().classes("w-full items-center no-wrap q-pl-lg"):
                        zeige_bild(erzeugen.bildordner() / name, "w-24")
                        self.bildwahl[t.id, name] = ui.input(txt("Bild beschreiben, um es zu verwenden"), placeholder=txt("z. B. Rechteck, 4 cm breit und 6 cm hoch"),
                                                             on_change=lambda: self._berechne(a)).classes("grow").props("maxlength=200 debounce=800")
            if not aufgaben:
                ui.label(txt("Keine passende Aufgabe gefunden. Unter Sammlung kannst du Arbeitsblätter einlesen.")).classes("text-grey-7")
        self.auswahl.visible = True
        await self._berechne(a)

    async def _berechne(self, a: dict) -> None:
        self.stand += 1
        stand = self.stand
        self.vorhaben = None
        self.los.disable()
        self.kosten.text = txt("Kosten werden berechnet …")
        self.anfrage.text = ""
        self._zeige_pruefkosten()
        try:
            wahl = {"fach": a["fach"], "klasse": a["klasse"], "niveaus": a["niveaus"], "zeichnungen": a["zeichnungen"],
                    "aufgaben": [i for i, b in self.vorlagen.items() if b.value], "standards": [i for i, b in self.standards.items() if b.value]}
            zugang = self._zugang(self.e.anbieter)
            if a["ganz"]:
                v = await run.io_bound(partial(stunde.plane, self.e, zugang, a["wunsch"], pruefen=self.pruefwahl.value, **wahl))
            else:
                v = await run.io_bound(partial(erzeugen.plane, self.e, zugang, a["wunsch"], anzahl=a["anzahl"], art=a["art"], **a["rahmen"],
                                               bilder=[(name, feld.value or "") for (i, name), feld in self.bildwahl.items() if self.vorlagen[i].value], **wahl))
        except Fehler as x:
            if stand == self.stand:
                self.kosten.text = str(x)
            return
        if stand == self.stand:
            self.vorhaben = v
            erstes = v.folien if isinstance(v, stunde.Stunde) else v
            self.kosten.text = txt("Etwa {kosten}, höchstens {hoechstens} ({id})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=erstes.modell.id)
            self.anfrage.text = "\n\n---\n\n".join(x.anfrage for x in v.teile) if isinstance(v, stunde.Stunde) else v.anfrage
            self._zeige_pruefkosten()
            self.los.enable()

    async def _erzeuge(self) -> None:
        if self.vorhaben is None:
            return
        v, e = self.vorhaben, self.e
        if isinstance(v, stunde.Stunde):
            await self._erzeuge_stunde(v)
            return
        erg, ordner = await run.io_bound(lambda: dienst.erstelle(e, v, dienst.zugang(e), pruefen=e.pruefen))
        text = txt("Fertig, aus dem Speicher ohne neue Kosten.") if erg.aus_speicher else txt("Fertig. Kosten: {kosten}.", kosten=geld(erg.kosten))
        if erg.fehlend:
            text += txt(" {fehlend} Folien waren unvollständig und fehlen.", fehlend=erg.fehlend) if v.art is FOLIEN else txt(" {fehlend} Aufgaben waren unvollständig und fehlen.", fehlend=erg.fehlend)
        ui.notify(text, type="positive")
        if erg.pruef_fehler:
            melde_fehler(txt("Die KI-Prüfung ist nicht gelungen: {grund}", grund=erg.pruef_fehler))
        self._zeige_verbrauch()
        self.reiter.value = "Arbeitsblätter"
        self._oeffne(ordner)

    async def _erzeuge_stunde(self, s: stunde.Stunde) -> None:
        e = self.e
        try:
            r = await run.io_bound(lambda: stunde.erstelle(e, s, dienst.zugang(e)))
        finally:
            self._zeige_verbrauch()
        ui.notify(txt("Fertig. Kosten: {kosten}.", kosten=geld(r.kosten)), type="positive")
        if r.hinweise:
            ui.notify("\n".join(r.hinweise), type="warning", multi_line=True, timeout=0, close_button="OK", classes="whitespace-pre-line")
        self.reiter.value = "Arbeitsblätter"
        self._zeige_liste()

    # --- Arbeitsblätter ---

    def _arbeitsblaetter(self) -> None:
        self.blattbereich = ui.column().classes("w-full")
        self._zeige_liste()

    def _zeige_liste(self) -> None:
        self.ordner = None
        self.blattbereich.clear()
        with self.blattbereich:
            ueberschrift(txt("Arbeitsblätter"))
            fertige = erzeugen.fertige(self.e.pfad)
            if not fertige:
                ui.label(txt("Hier erscheinen deine fertigen Arbeitsblätter, Klassenarbeiten und Folien.")).classes("text-grey-7")
            for p in fertige:
                with ui.card().classes("w-full cursor-pointer q-py-sm").on("click", lambda p=p: self._oeffne(p)), ui.row().classes("w-full items-center no-wrap"):
                    symbol, name = {BLATT.name: ("description", txt("Arbeitsblatt")), KLASSENARBEIT.name: ("grading", txt("Klassenarbeit")), FOLIEN.name: ("slideshow", txt("Folien"))}[erzeugen.art_von(p).name]
                    ui.icon(symbol).classes("text-grey-7 text-lg")
                    ui.label(p.name).classes("font-bold grow")
                    ui.label(name).classes("text-caption text-grey-7")

    def _oeffne(self, ordner: Path) -> None:
        if (ordner / erzeugen.FOLIENDATEI).exists():
            self._oeffne_folien(ordner)
            return
        try:
            blatt = erzeugen.lies_blatt(ordner / erzeugen.BLATTDATEI)
        except Fehler as x:
            melde_fehler(str(x))
            return
        self.ordner, self.blatt = ordner, blatt
        self.blattbereich.clear()
        with self.blattbereich:
            ui.button(txt("Alle Arbeitsblätter"), icon="arrow_back", on_click=self._zeige_liste).props("flat dense no-caps")
            ueberschrift(blatt.titel)
            if blatt.arbeit:
                with ui.row().classes("items-center"):
                    ui.label(punktezeile(blatt))
                    ui.button(txt("Angaben ändern"), icon="edit", on_click=self._bearbeite_angaben).props("flat dense no-caps")
            self.warnung = ui.label().classes("text-negative")
            with ui.row().classes("items-center"):
                self.ansicht = ui.toggle([*blatt.niveaus], value=blatt.niveaus[0], on_change=self._zeige_vorschau)
                self.mit_loesung = ui.switch(txt("Lösungen"), on_change=self._zeige_vorschau)
                ui.button(txt("Ordner mit PDFs öffnen"), icon="folder_open", on_click=lambda: typer.launch(str(ordner))).props("no-caps")
                als_word = ui.button(txt("Als Word speichern"), icon="description", on_click=lambda: self.arbeite(als_word, lambda: self._als_word(ordner))).props("outline no-caps")
                with ui.button(txt("Daraus machen"), icon="auto_awesome").props("outline no-caps") as machen, ui.menu():
                    for was, name in (("gruppe", txt("Gruppe B mit anderen Zahlen")), ("nachschrieb", txt("Nachschreibarbeit") if blatt.arbeit else txt("Neue Fassung mit anderen Zahlen")),
                                      ("ueben", txt("Übungsblatt mit Checkliste")), ("einfach+woerter", txt("Einfache Sprache und Wortliste")),
                                      ("einfach", txt("Nur einfache Sprache")), ("woerter", txt("Nur Wortliste"))):
                        ui.menu_item(name, lambda was=was: self.arbeite(machen, lambda: self._leite_ab(ordner, was))).mark(f"machen-{was}")
            with ui.row().classes("w-full no-wrap items-start"):
                self.bilder = ui.column().classes("w-3/5")
                with ui.column().classes("w-2/5 gap-2"):
                    self._pruefbereich(blatt, self._speichere)
                    for i, a in enumerate(blatt.aufgaben):
                        with ui.card().classes("w-full q-py-sm"), ui.row().classes("w-full items-center no-wrap"):
                            ui.label(txt("Aufgabe {nummer}: {titel}", nummer=i + 1, titel=a.titel)).classes("grow")
                            ui.button(icon="edit", on_click=lambda i=i: self._bearbeite(i)).props(f'flat dense aria-label="{txt("Aufgabe {nummer} bearbeiten", nummer=i + 1)}"').mark(f"bearbeiten-{i + 1}")
                            if len(blatt.aufgaben) > 1:
                                ui.button(icon="delete", on_click=lambda i=i: self._loesche(i)).props(f'flat dense aria-label="{txt("Aufgabe {nummer} löschen", nummer=i + 1)}"').mark(f"loeschen-{i + 1}")
                    ui.label(txt("Bitte alle Aufgaben und Lösungen vor dem Einsatz prüfen.")).classes("text-caption text-grey-7")
            # Gehört in den neuen Bereich, denn der bisherige samt gedrücktem Knopf ist gerade verschwunden.
            ui.timer(0, self._zeige_vorschau, once=True)

    async def _zeige_vorschau(self) -> None:
        falsch = satz.falsche_ergebnisse(self.blatt)
        self.warnung.text = txt("Ergebnis stimmt nicht: {stellen}", stellen='; '.join(falsch)) if falsch else ""
        bereich, wahl = self.bilder, (self.ansicht.value, self.mit_loesung.value)
        try:
            seiten = await run.io_bound(satz.seitenbilder, self.blatt, self.e.pfad, self.e.layout, *wahl, self.ordner)
        except Fehler as x:
            melde_fehler(str(x))
            return
        if bereich is not self.bilder or wahl != (self.ansicht.value, self.mit_loesung.value):
            return
        bereich.clear()
        with bereich:
            for s in seiten:
                ui.image("data:image/png;base64," + base64.b64encode(s).decode()).classes("w-full shadow-2").props(f'alt="{txt("Vorschau")}"')

    async def _speichere(self, neu: Blatt) -> bool:
        ordner = self.ordner
        try:
            await run.io_bound(dienst.aendere, self.e, ordner, neu)
        except (Fehler, OSError) as x:
            melde_fehler(str(x))
            return False
        ui.notify(txt("Gespeichert und PDFs neu gesetzt."), type="positive")
        self._oeffne(ordner)
        return True

    async def _loesche(self, i: int) -> None:
        if await frage_loeschen(txt("Aufgabe {nummer} für alle Niveaus löschen?", nummer=i + 1)):
            await self._speichere(pruefung.ohne_teil(self.blatt, i))

    def _bearbeite_angaben(self) -> None:
        """Titel, Arbeitszeit, Hilfsmittel und Notenschlüssel einer Klassenarbeit."""
        b = self.blatt
        with ui.dialog().props("persistent") as d, ui.card().classes("w-full").style("max-width: 600px"):
            ui.label(txt("Angaben ändern")).classes("text-lg font-bold")
            titel = ui.input(txt("Titel"), value=b.titel).classes("w-full")
            minuten = ui.number(txt("Arbeitszeit in Minuten"), value=b.arbeit.minuten, min=10, max=240, precision=0).classes("w-44")
            hilfsmittel = ui.input(txt("Hilfsmittel"), value=b.arbeit.hilfsmittel, placeholder=txt("keine")).classes("w-full").props("maxlength=200 stack-label")
            noten = ui.input(txt("Notenschlüssel"), value=zeige_schluessel(b.arbeit.schluessel)).classes("w-full")
            ui.label(schluesselhilfe()).classes("text-caption text-grey-7")
            with ui.row():
                async def fertig() -> None:
                    try:
                        if not (titel.value or "").strip():
                            raise Fehler(txt("Der Titel darf nicht leer sein."))
                        if not 10 <= (minuten.value or 0) <= 240:
                            raise Fehler(txt("Bitte eine Arbeitszeit von 10 bis 240 Minuten angeben."))
                        arbeit = Arbeit(minuten=int(minuten.value), hilfsmittel=(hilfsmittel.value or "").strip(), schluessel=lies_schluessel(noten.value or ""))
                    except Fehler as x:
                        melde_fehler(str(x))
                        return
                    d.close()
                    if not await self._speichere(b.model_copy(update={"titel": titel.value.strip(), "arbeit": arbeit})):
                        d.open()

                ui.button(txt("Angaben speichern"), on_click=fertig).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=d.close).props("flat no-caps")
        d.open()

    def _bearbeite(self, i: int) -> None:
        a: Aufgabe = self.blatt.aufgaben[i].model_copy(deep=True)
        with ui.dialog().props("persistent") as d, ui.card().classes("w-full").style("max-width: 850px"):
            ui.label(txt("Aufgabe {nummer} bearbeiten", nummer=i + 1)).classes("text-lg font-bold")
            ui.label(txt(r"Formeln stehen zwischen Dollarzeichen, z. B. $\frac{1}{2}$. Drei Unterstriche ergeben ein Kästchen.")).classes("text-caption text-grey-7")
            ui.input(txt("Titel")).bind_value(a, "titel").classes("w-full")
            ui.textarea(txt("Arbeitsanweisung für alle Niveaus")).bind_value(a, "auftrag").props("autogrow").classes("w-full")
            zeilen = ui.number(txt("Schreiblinien je Teilaufgabe"), value=a.zeilen, min=0, max=20, precision=0).classes("w-52")
            self._bild_felder(a)
            with ui.tabs() as tabs:
                for n in self.blatt.niveaus:
                    ui.tab(n, label=txt("Niveau {n}", n=n)).props("no-caps")
            with ui.tab_panels(tabs, value=self.ansicht.value, animated=False).classes("w-full"):
                for n in self.blatt.niveaus:
                    with ui.tab_panel(n):
                        self._niveau_felder(a, n)
            with ui.row():
                async def fertig() -> None:
                    try:
                        geprueft = Aufgabe.model_validate({**a.model_dump(), "titel": a.titel.strip(), "zeilen": int(zeilen.value or 0)})
                        if self.blatt.arbeit and not all(x.p for t in geprueft.niveaus.values() for x in t.items):
                            ui.notify(txt("Jede Teilaufgabe braucht mindestens einen Punkt."), type="negative")
                            return
                    except ValueError:
                        ui.notify(txt("Titel, Fragen und Lösungen dürfen nicht leer sein."), type="negative")
                        return
                    neu = self.blatt.model_copy(deep=True)
                    neu.aufgaben[i] = geprueft
                    d.close()
                    if not await self._speichere(neu):
                        d.open()

                ui.button(txt("Aufgabe speichern"), on_click=fertig).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=d.close).props("flat no-caps")
        d.open()

    def _bild_felder(self, a: Aufgabe) -> None:
        """Bild bei der Aufgabe: eines aus den Vorlagen oder eine eigene Datei."""
        ordner = self.ordner

        @ui.refreshable
        def auswahl() -> None:
            kandidaten = [n for n in dict.fromkeys([a.bild, *self.blatt.bilder]) if n and (ordner / "bilder" / n).is_file()]
            with ui.row().classes("items-center"):
                ui.label(txt("Bild"))
                for nr, name in enumerate(kandidaten, 1):
                    with ui.column().classes("items-center gap-0"):
                        zeige_bild(ordner / "bilder" / name, "w-24")
                        if name == a.bild:
                            ui.button(txt("Entfernen"), on_click=lambda: waehle("")).props("flat dense no-caps")
                        else:
                            ui.button(txt("Verwenden"), on_click=lambda name=name: waehle(name)).props(f'outline dense no-caps aria-label="{txt("Bild {nummer} verwenden", nummer=nr)}"')
                ui.upload(label=txt("Eigenes Bild wählen"), auto_upload=True, max_file_size=bilder.GROESSTE_DATEI, on_upload=lade).props("accept=image/* flat bordered").classes("w-64")

        def waehle(name: str) -> None:
            if name != a.bild:
                a.bild, a.bildtext = name, ""
                auswahl.refresh()

        async def lade(x) -> None:
            try:
                waehle(await run.io_bound(dienst.neues_bild, ordner, await x.file.read()))
            except Fehler as f:
                melde_fehler(str(f))

        auswahl()

    def _niveau_felder(self, a: Aufgabe, n: str) -> None:
        teil = a.niveaus[n]
        if teil.figur:
            with ui.row().classes("items-center") as zeile:
                ui.label(txt("Mit Zeichnung"))
                ui.button(txt("Zeichnung entfernen"), on_click=lambda: (setattr(teil, "figur", None), zeile.set_visibility(False))).props("flat dense no-caps")
        ui.textarea(txt("Zusatz nur für Niveau {n}", n=n)).bind_value(teil, "zusatz").props("autogrow").classes("w-full")
        self._item_felder(teil.items, mit_punkten=bool(self.blatt.arbeit))

    def _item_felder(self, liste: list[Item], mit_punkten: bool = False) -> None:
        @ui.refreshable
        def items() -> None:
            for k, item in enumerate(liste):
                with ui.row().classes("w-full no-wrap items-start"):
                    ui.label(f"{chr(97 + k)})").classes("q-mt-md")
                    ui.textarea(txt("Frage")).bind_value(item, "f").props("autogrow").classes("w-1/2")
                    ui.textarea(txt("Lösung")).bind_value(item, "l").props("autogrow").classes("w-1/2")
                    weg = ui.button(icon="delete", on_click=lambda k=k: (liste.pop(k), items.refresh())).props(f'flat dense aria-label="{txt("Teilaufgabe {teil} entfernen", teil=chr(97 + k))}"').classes("q-mt-sm")
                    weg.set_enabled(len(liste) > 1)
                if mit_punkten:
                    with ui.row().classes("w-full no-wrap items-start q-pl-lg"):
                        ui.number(txt("Punkte"), min=1, max=100, precision=0).bind_value(item, "p", forward=lambda x: int(x or 0)).classes("w-24")
                        ui.input(txt("Wofür es die Punkte gibt (steht bei den Lösungen)")).bind_value(item, "b").classes("grow")
            if len(liste) < 26:
                ui.button(txt("Teilaufgabe"), icon="add", on_click=lambda: (liste.append(Item.model_construct(f="", l="", p=int(mit_punkten), b="")), items.refresh())).props("flat no-caps")

        items()

    # --- KI-Prüfung ---

    def _pruefbereich(self, werk: Blatt | Foliensatz, speichere: Callable[[Blatt | Foliensatz], Awaitable[bool]]) -> None:
        """Befunde der KI-Prüfung mit Knöpfen zum Übernehmen und Verwerfen, dazu der Knopf für eine neue Prüfung."""
        ordner = self.ordner

        async def verwirf(b: Befund) -> None:
            try:
                await run.io_bound(dienst.speichere_quelle, ordner, pruefung.verwirf(werk, b))
            except OSError as x:
                melde_fehler(str(x))
                return
            self._oeffne(ordner)

        with ui.card().classes("w-full q-py-sm"):
            with ui.row().classes("w-full items-center no-wrap"):
                ui.label(txt("KI-Prüfung")).classes("font-bold grow")
                knopf = ui.button(txt("Noch einmal prüfen") if werk.pruefung else txt("Prüfen lassen"), icon="fact_check", on_click=lambda: self.arbeite(knopf, lambda: self._pruefe(ordner))).props("flat dense no-caps")
            if not werk.pruefung:
                ui.label(txt("Eine KI sucht Fehler in Inhalt und Lösungen. Du entscheidest über jeden Hinweis.")).classes("text-caption text-grey-7")
                return
            befunde = pruefung.offene(werk)
            if pruefung.geaendert(werk):
                ui.label(txt("Seit der Prüfung wurde etwas geändert.")).classes("text-caption text-grey-7")
            if not befunde:
                ui.label(txt("Keine offenen Hinweise. Bitte trotzdem selbst prüfen.")).classes("text-caption text-grey-7")
            for i, b in enumerate(befunde, 1):
                ui.separator()
                with ui.column().classes("w-full gap-1"):
                    ui.label(pruefung.ort(werk, b)).classes("font-bold text-body2")
                    ui.label(klartext(b.problem))
                    if b.neu:
                        ui.label(txt("Vorschlag: {neu}", neu=klartext(b.neu))).classes("whitespace-pre-wrap text-primary")
                    with ui.row():
                        if b.neu:
                            ui.button(txt("Übernehmen"), on_click=lambda b=b: speichere(pruefung.uebernimm(werk, b))).props("dense outline no-caps").mark(f"uebernehmen-{i}")
                        ui.button(txt("Verwerfen"), on_click=lambda b=b: verwirf(b)).props("dense flat no-caps").mark(f"verwerfen-{i}")

    async def _pruefe(self, ordner: Path) -> None:
        z = await run.io_bound(dienst.zugang, self.e)
        v = await run.io_bound(lambda: erzeugen.plane_pruefung(self.e, z, erzeugen.lies_werk(ordner)))
        # Das Fenster bleibt bis zum Ende offen, damit niemand gleichzeitig dasselbe Blatt ändert.
        with ui.dialog().props("persistent") as d, ui.card().classes("w-full").style("max-width: 700px"):
            ui.label(txt("Von der KI prüfen lassen")).classes("text-lg font-bold")
            ui.label(txt("Etwa {kosten}, höchstens {hoechstens} ({id})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.modell.id))
            with ui.expansion(txt("Was wird gesendet?")).classes("w-full"):
                ui.label(v.anfrage).classes("whitespace-pre-wrap text-caption")
                ui.label(v.art.regeln).classes("whitespace-pre-wrap text-caption text-grey-7")
            with ui.row() as knoepfe:
                ui.button(txt("Prüfung starten"), on_click=lambda: d.submit(True)).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=lambda: d.submit(False)).props("flat no-caps")
            laeuft = ui.row().classes("items-center")
            with laeuft:
                ui.spinner()
                ui.label(txt("Die KI prüft …"))
            laeuft.visible = False
        try:
            if not await d:
                return
            knoepfe.visible, laeuft.visible = False, True
            d.open()
            _, kosten, _ = await run.io_bound(lambda: dienst.pruefe(self.e, ordner, z, v, frisch=True))
        finally:
            d.close()
            self._zeige_verbrauch()
        ui.notify(txt("Geprüft. Kosten: {kosten}.", kosten=geld(kosten)), type="positive")
        if self.ordner == ordner:
            self._oeffne(ordner)

    async def _bestaetige(self, ueberschrift_: str, preis: str, gesendet: list[str], hinweise: list[str], tu: Callable):
        """Zeigt Preis und Anfrage, sendet erst nach Zustimmung und hält das Fenster bis zum Ende offen."""
        # Nicht im Menü anlegen, aus dem der Aufruf kommt: Das schließt sich und mit ihm der Dialog.
        with self.blattbereich, ui.dialog().props("persistent") as d, ui.card().classes("w-full").style("max-width: 700px"):
            ui.label(ueberschrift_).classes("text-lg font-bold")
            ui.label(preis)
            for h in hinweise:
                ui.label(h).classes("text-negative")
            with ui.expansion(txt("Was wird gesendet?")).classes("w-full"):
                for text in gesendet:
                    ui.label(text).classes("whitespace-pre-wrap text-caption")
            with ui.row() as knoepfe:
                ui.button(txt("Senden"), on_click=lambda: d.submit(True)).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=lambda: d.submit(False)).props("flat no-caps")
            laeuft = ui.row().classes("items-center")
            with laeuft:
                ui.spinner()
                ui.label(txt("Die KI arbeitet …"))
            laeuft.visible = False
        try:
            if not await d:
                return None
            knoepfe.visible, laeuft.visible = False, True
            d.open()
            return await run.io_bound(tu)
        finally:
            d.close()
            self._zeige_verbrauch()

    async def _als_word(self, ordner: Path) -> None:
        dateien = await run.io_bound(dienst.speichere_word, ordner)
        ui.notify(txt("Gespeichert: {dateien}", dateien=", ".join(d.name for d in dateien)), type="positive")
        typer.launch(str(ordner))

    async def _leite_ab(self, ordner: Path, was: str) -> None:
        z = await run.io_bound(dienst.zugang, self.e)
        v = await run.io_bound(ableiten.plane, self.e, z, ordner, was)
        preis = txt("Etwa {kosten}, höchstens {hoechstens} ({id})", kosten=geld(v.kosten), hoechstens=geld(v.kosten_max), id=v.modell.id)
        r = await self._bestaetige(txt("Neues Blatt aus diesem machen"), preis, [v.anfrage, v.art.regeln], v.hinweise, lambda: ableiten.erzeuge(self.e, v, z))
        if r is None:
            return
        ui.notify(txt("Fertig. Kosten: {kosten}.", kosten=geld(r.kosten)), type="positive")
        if r.hinweise:
            ui.notify("\n".join(r.hinweise), type="warning", multi_line=True, timeout=0, close_button="OK", classes="whitespace-pre-line")
        self._oeffne(r.ordner)

    # --- Folien ---

    def _oeffne_folien(self, ordner: Path) -> None:
        try:
            satz_ = erzeugen.lies_folien(ordner / erzeugen.FOLIENDATEI)
        except Fehler as x:
            melde_fehler(str(x))
            return
        self.ordner = ordner
        self.blattbereich.clear()
        with self.blattbereich:
            ui.button(txt("Alle Arbeitsblätter"), icon="arrow_back", on_click=self._zeige_liste).props("flat dense no-caps")
            ueberschrift(satz_.titel)
            if falsch := folien.falsche_ergebnisse(satz_):
                ui.label(txt("Ergebnis stimmt nicht: {stellen}", stellen="; ".join(falsch))).classes("text-negative")
            with ui.row().classes("items-center"):
                ui.button(txt("PowerPoint öffnen"), icon="slideshow", on_click=lambda: typer.launch(str(ordner / satz_.pptx))).props("no-caps")
                ui.button(txt("PDF öffnen"), icon="picture_as_pdf", on_click=lambda: typer.launch(str(ordner / "Folien.pdf"))).props("outline no-caps")
                ui.button(txt("Ordner öffnen"), icon="folder_open", on_click=lambda: typer.launch(str(ordner))).props("outline no-caps")
            with ui.row().classes("w-full no-wrap items-start"):
                bilder = ui.column().classes("w-3/5")
                with ui.column().classes("w-2/5 gap-2"):
                    self._pruefbereich(satz_, self._speichere_folien)
                    for i, (nr, f) in enumerate(zip(folien.nummern(satz_), satz_.folien, strict=True)):
                        with ui.card().classes("w-full q-py-sm"), ui.row().classes("w-full items-center no-wrap"):
                            ui.label(txt("Folie {nummer}: {titel}", nummer=nr, titel=f.titel)).classes("grow")
                            ui.button(icon="edit", on_click=lambda i=i, nr=nr: self._bearbeite_folie(satz_, i, nr)).props(f'flat dense aria-label="{txt("Folie {nummer} bearbeiten", nummer=nr)}"').mark(f"folie-bearbeiten-{nr}")
                            if len(satz_.folien) > 1:
                                ui.button(icon="delete", on_click=lambda i=i, nr=nr: self._loesche_folie(satz_, i, nr)).props(f'flat dense aria-label="{txt("Folie {nummer} löschen", nummer=nr)}"').mark(f"folie-loeschen-{nr}")
                    ui.label(txt("Bitte alle Folien vor dem Einsatz prüfen. Titel- und Lösungsfolien entstehen von selbst.")).classes("text-caption text-grey-7")

            async def vorschau() -> None:
                try:
                    seiten = await run.io_bound(satz.folienbilder, satz_)
                except Fehler as x:
                    melde_fehler(str(x))
                    return
                if self.ordner != ordner or bilder.is_deleted:
                    return
                with bilder:
                    for nr, s in enumerate(seiten, 1):
                        ui.image("data:image/png;base64," + base64.b64encode(s).decode()).classes("w-full shadow-2").props(f'alt="{txt("Folie {nummer}", nummer=nr)}"')

            ui.timer(0, vorschau, once=True)

    async def _speichere_folien(self, neu: Foliensatz) -> bool:
        ordner = self.ordner
        try:
            datei = await run.io_bound(dienst.speichere_folien, ordner, neu)
        except (Fehler, OSError) as x:
            melde_fehler(str(x))
            return False
        if datei.name == neu.pptx:
            ui.notify(txt("Gespeichert. PowerPoint und PDF sind neu."), type="positive")
        else:
            ui.notify(txt("„{alt}“ wurde außerhalb der App geändert und bleibt, wie sie ist. Die neue Fassung heißt „{neu}“.", alt=neu.pptx, neu=datei.name), type="warning", multi_line=True, timeout=0, close_button="OK")
        self._oeffne_folien(ordner)
        return True

    async def _loesche_folie(self, s: Foliensatz, i: int, nr: int) -> None:
        if await frage_loeschen(txt("Folie {nummer} löschen?", nummer=nr)):
            await self._speichere_folien(pruefung.ohne_teil(s, i))

    def _bearbeite_folie(self, s: Foliensatz, i: int, nr: int) -> None:
        f: Folie = s.folien[i].model_copy(deep=True)
        mit_aufgaben = f.art == "aufgaben"
        with ui.dialog().props("persistent") as d, ui.card().classes("w-full").style("max-width: 850px"):
            ui.label(txt("Folie {nummer} bearbeiten", nummer=nr)).classes("text-lg font-bold")
            ui.label(txt(r"Formeln stehen zwischen Dollarzeichen, z. B. $\frac{1}{2}$.")).classes("text-caption text-grey-7")
            ui.input(txt("Titel")).bind_value(f, "titel").classes("w-full")
            punkte = ui.textarea(txt("Arbeitsanweisung für alle Niveaus") if mit_aufgaben else txt("Text, ein Punkt je Zeile"), value="\n".join(f.punkte)).props("autogrow").classes("w-full")
            if mit_aufgaben:
                with ui.tabs() as tabs:
                    for n in f.aufgaben:
                        ui.tab(n, label=txt("Niveau {n}", n=n)).props("no-caps")
                with ui.tab_panels(tabs, value=next(iter(f.aufgaben)), animated=False).classes("w-full"):
                    for n, liste in f.aufgaben.items():
                        with ui.tab_panel(n):
                            self._item_felder(liste)
            ui.textarea(txt("Notiz für dich, nicht auf der Folie")).bind_value(f, "notiz").props("autogrow").classes("w-full")
            with ui.row():
                async def fertig() -> None:
                    try:
                        geprueft = Folie.model_validate({**f.model_dump(), "titel": f.titel.strip(), "punkte": (punkte.value or "").split("\n")})
                    except ValueError:
                        ui.notify(txt("Titel, Text, Fragen und Lösungen dürfen nicht leer sein."), type="negative")
                        return
                    neu = s.model_copy(deep=True)
                    neu.folien[i] = geprueft
                    d.close()
                    if not await self._speichere_folien(neu):
                        d.open()

                ui.button(txt("Folie speichern"), on_click=fertig).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=d.close).props("flat no-caps")
        d.open()

    # --- Sammlung ---

    def _sammlung(self) -> None:
        ueberschrift(txt("Sammlung"))
        with ui.card().classes("w-full"):
            with ui.row().classes("w-full items-center"):
                self.quelle = ui.input(txt("Ordner oder Datei"), placeholder=txt("z. B. ~/Documents/Mathe")).classes("grow")
                if app.native.main_window:
                    ui.button(txt("Ordner wählen"), icon="folder_open", on_click=self._waehle_ordner).props("outline no-caps")
            with ui.row().classes("w-full items-center"):
                self.quellfach = ui.input(txt("Fach (freiwillig)"), placeholder="M").classes("w-40")
                self.quellklasse = ui.select(KLASSEN, label=txt("Klasse"), clearable=True).classes("w-28")
                lesen = ui.button(txt("Einlesen"), on_click=lambda: self.arbeite(lesen, self._lies_ein)).props("no-caps")
            self.fotos = ui.checkbox(txt("Auch Fotos aus dem Ordner lesen"))
            ui.label(txt("PDF, Word, PowerPoint, Text, Fotos und Scans. Fotos und Scans werden auf diesem Computer erkannt; bitte prüfe den Text.")).classes("text-caption text-grey-7")
            self.lesebericht = ui.label().classes("whitespace-pre-wrap")
        self.suchfeld = ui.input(txt("Sammlung durchsuchen"), on_change=self._zeige_sammlung).props("debounce=250 clearable").classes("w-full")
        ui.label(txt("Zum Ansehen oder Verbessern eine Aufgabe anklicken.")).classes("text-caption text-grey-7")
        spalten = [("titel", txt("Aufgabe")), ("datei", txt("Datei")), ("fach", txt("Fach")), ("klasse", txt("Klasse")), ("stand", txt("Hinweis"))]
        self.tabelle = ui.table(columns=[{"name": n, "label": t, "field": n, "align": "left"} for n, t in spalten], rows=[], row_key="id", pagination=25).classes("w-full")
        self.tabelle.on("rowClick", lambda x: self._bearbeite_text(x.args[1]["id"]))
        self._zeige_treffer(erzeugen.sammlung(self.e).alle())

    def _bearbeite_text(self, nummer: int) -> None:
        t = next((t for t in erzeugen.sammlung(self.e).alle() if t.id == nummer), None)
        if t is None:
            return
        with ui.dialog() as d, ui.card().classes("w-full").style("max-width: 850px"):
            ui.label(f"{t.titel} · {t.pfad.name}").classes("text-lg font-bold")
            if t.ungeprueft:
                ui.label(txt("Dieser Text wurde erkannt und kann Fehler enthalten, vor allem bei Formeln. Bitte lösche auch Namen. Erst nach dem Speichern wird er als Vorlage vorgeschlagen.")).classes("text-negative")
            for name in t.bilder:
                zeige_bild(erzeugen.bildordner() / name, "w-48")
            feld = ui.textarea(txt("Text"), value=t.text).props("autogrow").classes("w-full").mark("aufgabentext")
            with ui.row():
                async def speichere() -> None:
                    try:
                        await run.io_bound(dienst.aendere_text, self.e, nummer, feld.value or "")
                    except Fehler as x:
                        melde_fehler(str(x))
                        return
                    d.close()
                    self._veraltet()
                    await self._zeige_sammlung()

                ui.button(txt("Text speichern"), on_click=speichere).props("no-caps")
                ui.button(txt("Abbrechen"), on_click=d.close).props("flat no-caps")
        d.open()

    async def _waehle_ordner(self) -> None:
        import webview

        if ordner := await app.native.main_window.create_file_dialog(webview.FileDialog.FOLDER):
            self.quelle.value = ordner[0] if isinstance(ordner, (list, tuple)) else ordner

    async def _lies_ein(self) -> None:
        if not (self.quelle.value or "").strip():
            raise Fehler(txt("Bitte einen Ordner oder eine Datei angeben."))
        b = await self._mit_fortschritt(self.lesebericht, partial(dienst.lies_ein, fotos=self.fotos.value), self.e, [Path(self.quelle.value.strip())], (self.quellfach.value or "").strip() or None, self.quellklasse.value)
        # Nummern der Aufgaben können sich geändert haben.
        self._veraltet()
        self.lesebericht.text = "\n".join([*lesebericht(b), *(f"{p.name}: {t}" for p, t in b.fehler)])
        await self._zeige_sammlung()

    async def _zeige_sammlung(self) -> None:
        s, suche = erzeugen.sammlung(self.e), (self.suchfeld.value or "").strip()
        try:
            treffer = await run.io_bound(s.suche, suche) if suche else s.alle()
        except Fehler as x:
            melde_fehler(str(x))
            return
        # Beim Tippen kann eine ältere Suche später fertig werden als eine neuere.
        if suche == (self.suchfeld.value or "").strip():
            self._zeige_treffer(treffer)

    def _zeige_treffer(self, treffer: list[Treffer]) -> None:
        self.tabelle.rows = [{"id": t.id, "titel": t.titel, "datei": t.pfad.name, "fach": t.fach, "klasse": t.klasse, "stand": txt("bitte prüfen") if t.ungeprueft else ""} for t in treffer[:500]]
        self.tabelle.update()

    # --- Einstellungen ---

    def _einstellungen(self) -> None:
        ueberschrift(txt("Einstellungen"))
        with ui.card().classes("w-full"):
            # Zweisprachig, damit man die eigene Sprache in jeder Einstellung wiederfindet.
            ui.label("Sprache / Language").classes("font-bold")
            self.sprachwahl = ui.radio(SPRACHEN, value=self.e.sprache, on_change=self._wechsle_sprache).props("inline")
            ui.label(txt("Gilt nur für die App, nicht für die Arbeitsblätter.")).classes("text-caption text-grey-7")
        with ui.card().classes("w-full"):
            ui.label(txt("Bildungsplan laden")).classes("font-bold")
            with ui.row().classes("items-center"):
                holen = ui.button(txt("Fächerliste holen"), on_click=lambda: self.arbeite(holen, self._hole_faecher)).props("outline no-caps")
                self.planwahl = ui.select({}, label=txt("Fach"), with_input=True).classes("w-96")
                laden = ui.button(txt("Laden"), on_click=lambda: self.arbeite(laden, self._lade_plan)).props("no-caps")
                laden.bind_enabled_from(self.planwahl, "value", bool)
            self.planbericht = ui.label(txt("Der Wortlaut kommt von bildungsplaene-bw.de. Das kostet nichts.")).classes("text-caption text-grey-7 whitespace-pre-wrap")
        with ui.card().classes("w-full"):
            ui.label(txt("Suche nach Bedeutung")).classes("font-bold")
            ui.label(txt("Findet auch Aufgaben und Standards, in denen kein Wort aus deinem Wunsch steht. Dafür wird einmal ein Sprachmodell geladen (etwa 210 MB). Es arbeitet auf diesem Computer, ohne Kosten und ohne deine Texte zu senden.")).classes("text-caption text-grey-7")
            self.suchknopf = ui.button(on_click=lambda: self.arbeite(self.suchknopf, self._schalte_suche)).props("outline no-caps").mark("suche-schalten")
            self.suchstand = ui.label().classes("text-caption text-grey-7")
            self._zeige_suchart()
        with ui.card().classes("w-full"):
            ui.label(txt("KI-Zugang")).classes("font-bold")
            self.anbieter = ui.radio({k: v[0] for k, v in ANBIETER.items()}, value=self.e.anbieter, on_change=self._lade_modelle).props("inline")
            schluessel = ui.input(txt("API-Schlüssel"), password=True, placeholder=txt("wird im Schlüsselbund gespeichert")).classes("w-96")
            with ui.row().classes("w-full items-center"):
                self.modell = ui.select({}, label=txt("Modell zum Erzeugen"), with_input=True).classes("w-96").mark("modell")
                self.pruefmodell = ui.select({}, label=txt("Modell für die KI-Prüfung"), with_input=True).classes("w-96").mark("pruefmodell")
            self.modellstand = ui.label().classes("text-caption text-grey-7")
            self._zeige_modelle({})
            limit = ui.number(txt("Höchstens US-Dollar im Monat"), value=self.e.limit, min=0, max=1000).classes("w-60")
            self.verbrauch = ui.label().classes("text-caption text-grey-7")
            layouts = satz.layouts(self.e.pfad)
            layout = ui.select(layouts, label=txt("Layout der PDFs"), value=self.e.layout if self.e.layout in layouts else satz.EINGEBAUT).classes("w-60")
            noten = ui.input(txt("Notenschlüssel für neue Klassenarbeiten"), value=zeige_schluessel(self.e.notenschluessel)).classes("w-96")
            ui.label(schluesselhilfe()).classes("text-caption text-grey-7")

            def speichern() -> None:
                if limit.value is None:
                    melde_fehler(txt("Bitte eine Monatsgrenze angeben."))
                    return
                try:
                    schluessel_noten = lies_schluessel(noten.value or "")
                except Fehler as x:
                    melde_fehler(str(x))
                    return
                self.e = self.e.model_copy(update={
                    "notenschluessel": schluessel_noten, "anbieter": self.anbieter.value, "limit": float(limit.value), "layout": layout.value,
                    f"modell_{self.anbieter.value}": self.modell.value, f"pruefmodell_{self.anbieter.value}": self.pruefmodell.value})
                try:
                    ein.speichere(self.e)
                    if (schluessel.value or "").strip():
                        ein.speichere_schluessel(self.e.anbieter, schluessel.value)
                        schluessel.value = ""
                except Fehler as x:
                    melde_fehler(str(x))
                    return
                self._veraltet()
                ui.notify(txt("Gespeichert."), type="positive")

            ui.button(txt("Speichern"), on_click=speichern).props("no-caps")
        with ui.card().classes("w-full"):
            ui.label(txt("KI-Prüfung")).classes("font-bold")
            ui.label(txt("Hier steht, worauf die KI beim Prüfen achten soll. Was unter Lösungen steht, gilt auch für die Lösungen auf Folien.")).classes("text-caption text-grey-7")
            standard = {"pruefung_blatt": pruefung.BESCHREIBUNG_BLATT, "pruefung_arbeit": pruefung.BESCHREIBUNG_ARBEIT, "pruefung_loesungen": pruefung.BESCHREIBUNG_LOESUNGEN, "pruefung_folien": pruefung.BESCHREIBUNG_FOLIEN}
            namen = {"pruefung_blatt": txt("Arbeitsblätter"), "pruefung_arbeit": txt("Klassenarbeiten"), "pruefung_loesungen": txt("Lösungen"), "pruefung_folien": txt("Folien")}
            felder = {k: ui.textarea(namen[k], value=getattr(self.e, k) or standard[k]).props("autogrow maxlength=3000").classes("w-full").mark(k) for k in standard}

            def speichere_beschreibungen() -> None:
                # Unverändertes bleibt leer, damit spätere Verbesserungen der mitgelieferten Beschreibung ankommen.
                neu = {k: "" if (t := (f.value or "").strip()) == standard[k] else t for k, f in felder.items()}
                self.e = self.e.model_copy(update=neu)
                ein.speichere(self.e)
                for k, f in felder.items():
                    f.value = neu[k] or standard[k]
                self._veraltet()
                ui.notify(txt("Gespeichert."), type="positive")

            def setze_zurueck() -> None:
                for k, f in felder.items():
                    f.value = standard[k]
                speichere_beschreibungen()

            with ui.row():
                ui.button(txt("Beschreibungen speichern"), on_click=speichere_beschreibungen).props("no-caps")
                ui.button(txt("Mitgelieferte wiederherstellen"), on_click=setze_zurueck).props("flat no-caps")
        self._zeige_verbrauch()

    async def _lade_modelle(self) -> None:
        anbieter = self.anbieter.value
        if anbieter == self.modelle_von:
            # Schon geladen. Eine noch nicht gespeicherte Wahl bleibt stehen.
            return
        self.modelle_von = None
        self._zeige_modelle({})
        self.modellstand.text = txt("Modelle werden geladen …")
        try:
            preise = await run.io_bound(dienst.modellpreise, self.e, self._zugang(anbieter))
        except Fehler as x:
            if anbieter == self.anbieter.value:
                self.modellstand.text = str(x)
            return
        # Inzwischen kann ein anderer Anbieter gewählt sein.
        if anbieter == self.anbieter.value:
            self.modelle_von = anbieter
            self._zeige_modelle(preise)
            self.modellstand.text = txt("{zahl} Modelle, günstigste zuerst. Der Preis gilt ungefähr für ein Arbeitsblatt mit 4 Aufgaben auf drei Niveaus oder für dessen Prüfung. Sehr günstige Modelle können mehr Fehler machen.", zahl=len(preise))

    def _zeige_modelle(self, preise: dict[str, tuple[float, float]]) -> None:
        """Füllt beide Listen. Ohne Preise steht darin nur die gespeicherte Wahl."""
        anbieter = self.anbieter.value
        for feld, name, i in ((self.modell, "modell", 0), (self.pruefmodell, "pruefmodell", 1)):
            wahl = getattr(self.e, f"{name}_{anbieter}")
            optionen = {id: f"{id} · {geld(p[i])}" for id, p in sorted(preise.items(), key=lambda x: x[1][i])}
            if wahl not in optionen:
                # Auch eine Wahl, die der Anbieter nicht mehr hat, bleibt sichtbar, statt still zu verschwinden.
                optionen = {wahl: txt("{id} (nicht verfügbar)", id=wahl) if preise else wahl} | optionen
            if name == "pruefmodell":
                optionen = {"": txt("Dasselbe wie zum Erzeugen")} | {k: v for k, v in optionen.items() if k}
            feld.set_options(optionen, value=wahl)

    def _zeige_suchart(self) -> None:
        self.suchknopf.text = txt("Ausschalten und Sprachmodell löschen") if erzeugen.bedeutung(self.e) else txt("Laden und einschalten")

    async def _schalte_suche(self) -> None:
        ziel = "wort" if erzeugen.bedeutung(self.e) else "lokal"
        self.e = await self._mit_fortschritt(self.suchstand, dienst.stelle_suche_ein, self.e, ziel)
        self._zeige_suchart()
        self._veraltet()
        await self._zeige_sammlung()
        ui.notify(txt("Die Suche nach Bedeutung ist an.") if ziel == "lokal" else txt("Die Suche nach Bedeutung ist aus."), type="positive")

    def _wechsle_sprache(self) -> None:
        if self.sprachwahl.value == self.e.sprache:
            return
        if self.beschaeftigt:
            # Das Neuladen würde die Anzeige der laufenden Arbeit abbrechen.
            self.sprachwahl.value = self.e.sprache
            ui.notify(txt("Es läuft schon etwas. Bitte kurz warten."))
            return
        self.e = self.e.model_copy(update={"sprache": self.sprachwahl.value})
        ein.speichere(self.e)
        ui.navigate.reload()

    def _zeige_verbrauch(self) -> None:
        summe, anfragen = ein.kosten_monat()
        self.verbrauch.text = txt("Diesen Monat verbraucht: {kosten} in {anfragen} Anfragen", kosten=geld(summe), anfragen=anfragen)

    async def _hole_faecher(self) -> None:
        liste = await run.io_bound(dienst.faecher)
        self.eintraege = {f.id: f for f in liste if f.lesbar}
        self.planwahl.set_options({i: f"{f.fach} ({f.version})" for i, f in self.eintraege.items()})
        self.planbericht.text = txt("{zahl} Fachpläne verfügbar.", zahl=len(self.eintraege))

    async def _lade_plan(self) -> None:
        p = await self._mit_fortschritt(self.planbericht, dienst.lade_plan, self.e, self.eintraege[self.planwahl.value])
        self._zeige_faecher()
        self.planbericht.text = "\n".join([txt("{fach} ({version}): {zahl} Standards geladen.", fach=p.fach, version=p.version, zahl=sum(len(b.standards) for b in p.bereiche)), *(f"{m.ort}: {m.text}" for m in p.meldungen)])


def zeige_bild(datei: Path, breite: str) -> None:
    if datei.is_file():
        art = "jpeg" if datei.suffix == ".jpg" else "png"
        ui.image(f"data:image/{art};base64," + base64.b64encode(datei.read_bytes()).decode()).classes(breite).props(f'alt="{txt("Bild")}"')


def ueberschrift(text: str) -> None:
    ui.label(text).classes("text-2xl font-bold q-mb-sm")


async def frage_loeschen(frage: str) -> bool:
    with ui.dialog() as d, ui.card():
        ui.label(frage)
        with ui.row():
            ui.button(txt("Löschen"), color="negative", on_click=lambda: d.submit(True)).props("no-caps")
            ui.button(txt("Behalten"), on_click=lambda: d.submit(False)).props("flat no-caps")
    return bool(await d)


def melde_fehler(text: str) -> None:
    ui.notify(text, type="negative", multi_line=True, timeout=8000, close_button="OK")
