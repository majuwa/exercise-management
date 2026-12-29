"""Eine ganze Stunde: Folien, Arbeitsblatt und Hausaufgabe aus einem Wunsch. Drei Anfragen nacheinander,
damit Blatt und Hausaufgabe zu den Folien passen. Geprüft und wiederholt wird wie bei einzelnen Blättern."""

from dataclasses import dataclass, field, replace
from pathlib import Path

from . import dienst, erzeugen
from . import einstellungen as ein
from .ki import BLATT, FOLIEN, Zugang, schaetze, schreibe_anfrage
from .modelle import Blatt, Fehler, Foliensatz, Niveau
from .texte import geld, txt

FOLIENZAHL, BLATTZAHL, HAUSZAHL = 8, 4, 2
# So viel wird höchstens von einem Schritt an den nächsten weitergegeben. Der gezeigte Höchstpreis rechnet damit.
WEITERGABE = 600

SCHON_FOLIEN = "Arbeitsblatt zur Stunde. Die Folien behandeln: "
SCHON_BLATT = "Kurze Hausaufgabe zur Stunde, ohne Hilfe lösbar. Nicht wiederholen, was auf dem Arbeitsblatt stand: "
PLATZHALTER = "(wird nach dem vorigen Schritt eingesetzt)"


@dataclass
class Stunde:
    folien: erzeugen.Vorhaben
    blatt: erzeugen.Vorhaben
    haus: erzeugen.Vorhaben
    pruefen: bool

    @property
    def teile(self) -> list[erzeugen.Vorhaben]:
        return [self.folien, self.blatt, self.haus]

    @property
    def kosten(self) -> float:
        return sum(v.kosten + (v.pruefkosten[0] if self.pruefen else 0) for v in self.teile)

    @property
    def kosten_max(self) -> float:
        # Je Schritt kann eine Wiederholung für fehlende Teile dazukommen.
        return sum(2 * v.kosten_max + (v.pruefkosten[1] if self.pruefen else 0) for v in self.teile)


@dataclass
class Ergebnisse:
    ordner: list[Path] = field(default_factory=list)
    kosten: float = 0
    # Ein Satz je Teil, der nicht entstanden ist oder nicht vollständig
    hinweise: list[str] = field(default_factory=list)


def _mit_wunsch(v: erzeugen.Vorhaben, zusatz: str, laenge: int | None = None) -> erzeugen.Vorhaben:
    """Dasselbe Vorhaben mit ergänztem Wunsch und neu geschätztem Preis. laenge rechnet mit so vielen weiteren Zeichen."""
    inhalt = replace(v.inhalt, wunsch=f"{v.inhalt.wunsch}\n{zusatz}")
    anfrage = schreibe_anfrage(inhalt, v.art)
    fuer_preis = anfrage + "x" * (laenge or 0)
    _, grenze, kosten, kosten_max = schaetze(fuer_preis, v.art, inhalt.anzahl, inhalt.niveaus, v.modell)
    return replace(v, inhalt=inhalt, anfrage=anfrage, grenze=grenze, kosten=kosten, kosten_max=kosten_max)


def plane(e: ein.Einstellungen, zugang: Zugang, wunsch: str, *, fach: str, klasse: str, niveaus: list[Niveau], aufgaben: list[int] | None = None,
          standards: list[str] | None = None, vorlagen: int = 3, zeichnungen: bool = False, pruefen: bool = False) -> Stunde:
    gemeinsam = {"fach": fach, "klasse": klasse, "niveaus": niveaus, "aufgaben": aufgaben, "standards": standards, "vorlagen": vorlagen}
    folien = erzeugen.plane(e, zugang, wunsch, anzahl=FOLIENZAHL, art=FOLIEN, **gemeinsam)
    blatt = erzeugen.plane(e, zugang, wunsch, anzahl=BLATTZAHL, art=BLATT, zeichnungen=zeichnungen, **gemeinsam)
    haus = erzeugen.plane(e, zugang, wunsch, anzahl=HAUSZAHL, art=BLATT, zeichnungen=zeichnungen, **gemeinsam)
    return Stunde(folien, _mit_wunsch(blatt, SCHON_FOLIEN + PLATZHALTER, WEITERGABE), _mit_wunsch(haus, SCHON_BLATT + PLATZHALTER, WEITERGABE), pruefen)


def _einsetzen(v: erzeugen.Vorhaben, anfang: str, inhalt: str) -> erzeugen.Vorhaben:
    ohne = replace(v, inhalt=replace(v.inhalt, wunsch=v.inhalt.wunsch.split(f"\n{anfang}")[0]))
    return _mit_wunsch(ohne, anfang + inhalt[:WEITERGABE]) if inhalt else _mit_wunsch(ohne, anfang.split(".")[0] + ".")


def erstelle(e: ein.Einstellungen, s: Stunde, zugang: Zugang, layout: str | None = None, frisch: bool = False) -> Ergebnisse:
    dienst.pruefe_layout(e, layout or e.layout)
    rest = e.limit - ein.kosten_monat()[0]
    if s.kosten_max > rest:
        raise Fehler(txt("Die ganze Stunde könnte bis zu {hoechstens} kosten. In diesem Monat sind noch {rest} frei. Es wurde nichts gesendet.",
                         hoechstens=geld(s.kosten_max), rest=geld(max(rest, 0))))
    aus = Ergebnisse()
    titel = ""
    vorher = ein.kosten_monat()[0]

    def schritt(v: erzeugen.Vorhaben, fassung: str):
        def benenne(werk: Blatt | Foliensatz) -> None:
            if isinstance(werk, Blatt):
                werk.titel, werk.fassung = titel or werk.titel, fassung

        erg, ordner = dienst.erstelle(e, v, zugang, layout, frisch, s.pruefen, anpassen=benenne)
        aus.ordner.append(ordner)
        if erg.fehlend:
            aus.hinweise.append(txt("{teil}: {fehlend} Teile waren unvollständig und fehlen.", teil=fassung, fehlend=erg.fehlend))
        if erg.pruef_fehler:
            aus.hinweise.append(txt("Die KI-Prüfung ist nicht gelungen: {grund}", grund=erg.pruef_fehler))
        return erg.werk

    folien = schritt(s.folien, "Folien")
    titel = folien.titel
    weiter = "; ".join(f"{f.titel}: {', '.join(f.punkte[:2])}" for f in folien.folien if f.art in ("erklaerung", "beispiel", "merke"))
    for vorhaben, anfang, fassung in ((s.blatt, SCHON_FOLIEN, "Arbeitsblatt"), (s.haus, SCHON_BLATT, "Hausaufgabe")):
        try:
            werk = schritt(_einsetzen(vorhaben, anfang, weiter), fassung)
            weiter = "; ".join(f"{a.titel}: {next(iter(a.niveaus.values())).items[0].f}" for a in werk.aufgaben)
        except Fehler as x:
            aus.hinweise.append(txt("{teil} ist nicht entstanden: {grund}", teil=fassung, grund=str(x)))
    # Auch was ohne Ergebnis blieb, wurde bezahlt.
    aus.kosten = ein.kosten_monat()[0] - vorher
    return aus
