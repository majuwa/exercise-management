"""Die Sammlung eingelesener Arbeitsblätter. Die Dateien bleiben, wo sie sind; gespeichert wird nur ihr Text."""

import hashlib
import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path

from . import bilder as bi
from .auftrag import Angaben
from .bedeutung import Bedeutung, Fortschritt
from .einlesen import FORMATE, FOTOFORMATE, LESER, lies, saeubere, teile
from .modelle import Fehler
from .suche import rangfolge, verbinde
from .texte import txt

BEREICH = "sammlung"
_SCHEMA = """
create table if not exists datei (
  id integer primary key, pfad text unique not null, pruefsumme text not null,
  fach text not null, klasse text not null, leser integer not null default 0, korrigiert integer not null default 0);
create table if not exists aufgabe (
  id integer primary key autoincrement, datei integer not null references datei(id) on delete cascade,
  nr integer not null, titel text not null, text text not null, ungeprueft integer not null default 0);
"""


@dataclass(frozen=True)
class Treffer:
    id: int
    pfad: Path
    fach: str
    klasse: str
    titel: str
    text: str
    # Durch Texterkennung entstanden und von der Lehrkraft noch nicht angesehen: nie automatisch senden.
    ungeprueft: bool = False
    wert: float = 0

    @property
    def suchtext(self) -> str:
        return f"{self.pfad.stem} {self.titel} {bi.ohne_marken(self.text)}"

    @property
    def bilder(self) -> list[str]:
        return bi.namen(self.text)


@dataclass
class Bericht:
    neu: int = 0
    unveraendert: int = 0
    aufgaben: int = 0
    fehler: list[tuple[Path, str]] = None  # type: ignore[assignment]

    def __post_init__(self):
        self.fehler = []


class Sammlung:
    def __init__(self, datei: Path, bedeutung: Bedeutung | None = None):
        datei.parent.mkdir(parents=True, exist_ok=True)
        self._datei = datei
        self.bildordner = datei.parent / "bilder"
        self._bedeutung = bedeutung
        with closing(self._db()) as db:
            db.executescript(_SCHEMA)
            # Ältere Sammlungen haben noch die Pflichtspalte „herkunft“.
            if any(z[1] == "herkunft" for z in db.execute("pragma table_info(datei)")):
                db.execute("alter table datei drop column herkunft")
            for tabelle, spalte in (("datei", "leser"), ("datei", "korrigiert"), ("aufgabe", "ungeprueft")):
                if not any(z[1] == spalte for z in db.execute(f"pragma table_info({tabelle})")):
                    db.execute(f"alter table {tabelle} add column {spalte} integer not null default 0")

    def _db(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._datei)
        db.execute("pragma foreign_keys = on")
        return db

    def einlesen(self, pfade: list[Path], fach: str | None, klasse: str | None, fotos: bool = False) -> Bericht:
        """Liest Dateien und ganze Ordner. Unveränderte Dateien werden übersprungen, Angaben aber übernommen.
        Es gelten die übergebenen Angaben, sonst die aus uebung.toml."""
        b = Bericht()
        angaben = Angaben()
        with closing(self._db()) as db:
            for pfad, wurzel in _dateien(pfade, fotos):
                a = angaben.fuer(pfad, wurzel)
                fa, kl = fach or a.fach, klasse or a.klasse
                try:
                    summe = hashlib.sha256(pfad.read_bytes()).hexdigest()
                    alt = db.execute("select id, pruefsumme, leser, korrigiert from datei where pfad = ?", (str(pfad),)).fetchone()
                    # Von Hand Verbessertes bleibt, solange die Datei selbst gleich ist.
                    gleich = alt is not None and alt[1] == summe and (alt[2] == LESER or bool(alt[3]))
                    gelesen = None if gleich else lies(pfad, self.bildordner)
                    aufgaben = [] if gleich else teile(gelesen.text)
                except (Fehler, OSError) as e:
                    b.fehler.append((pfad, str(e)))
                    continue
                with db:
                    if alt is None:
                        did = db.execute("insert into datei (pfad, pruefsumme, fach, klasse) values (?, ?, ?, ?)",
                                         (str(pfad), summe, fa or "", kl or "")).lastrowid
                    else:
                        did = alt[0]
                        db.execute("update datei set pruefsumme = ?, fach = coalesce(?, fach), klasse = coalesce(?, klasse) where id = ?",
                                   (summe, fa, kl, did))
                    if gleich:
                        b.unveraendert += 1
                        continue
                    db.execute("update datei set leser = ?, korrigiert = 0 where id = ?", (LESER, did))
                    db.execute("delete from aufgabe where datei = ?", (did,))
                    db.executemany("insert into aufgabe (datei, nr, titel, text, ungeprueft) values (?, ?, ?, ?, ?)",
                                   [(did, i, titel, text, int(not gelesen.erkannt.isdisjoint(text.split("\n")))) for i, (titel, text) in enumerate(aufgaben, 1)])
                    b.fehler += [(pfad, h) for h in gelesen.hinweise]
                b.neu += 1
                b.aufgaben += len(aufgaben)
        return b

    def setze_text(self, nummer: int, text: str) -> None:
        """Speichert den von der Lehrkraft angesehenen oder verbesserten Text einer Aufgabe."""
        text = saeubere(text)
        if not text:
            raise Fehler(txt("Der Text darf nicht leer sein."))
        with closing(self._db()) as db, db:
            zeile = db.execute("select datei, titel from aufgabe where id = ?", (nummer,)).fetchone()
            if not zeile:
                raise Fehler(txt("Aufgabe {nummer} gibt es in der Sammlung nicht.", nummer=nummer))
            titel = zeile[1] if zeile[1] == "Vorspann" else teile(text)[0][0]
            db.execute("update aufgabe set titel = ?, text = ?, ungeprueft = 0 where id = ?", (titel, text, nummer))
            db.execute("update datei set korrigiert = 1 where id = ?", (zeile[0],))

    def entfernen(self, pfad: Path) -> int:
        """Entfernt eine Datei oder alles aus einem Ordner aus der Sammlung. Die Dateien selbst bleiben."""
        ziel = pfad.expanduser().resolve()
        with closing(self._db()) as db, db:
            ids = [(i,) for i, p in db.execute("select id, pfad from datei") if Path(p) == ziel or ziel in Path(p).parents]
            db.executemany("delete from datei where id = ?", ids)
            return len(ids)

    def alle(self, fach: str = "", klasse: str = "") -> list[Treffer]:
        """Aufgaben mit passendem Fach und passender Klasse. Dateien ohne Angabe sind immer dabei."""
        with closing(self._db()) as db:
            return [Treffer(z[0], Path(z[1]), *z[2:6], ungeprueft=bool(z[6])) for z in db.execute(
                "select a.id, d.pfad, d.fach, d.klasse, a.titel, a.text, a.ungeprueft from aufgabe a join datei d on d.id = a.datei "
                "where (? = '' or d.fach = '' or lower(d.fach) = lower(?)) and (? = '' or d.klasse = '' or d.klasse = ?) order by d.pfad, a.nr",
                (fach, fach, klasse, klasse))]

    def suche(self, frage: str, fach: str = "", klasse: str = "") -> list[Treffer]:
        alle = self.alle(fach, klasse)
        texte = [t.suchtext for t in alle]
        rang = rangfolge(frage, texte)
        if self._bedeutung:
            rang = verbinde(rang, self._bedeutung.naehe(BEREICH, frage, texte))
        return [replace(alle[i], wert=w) for i, w in rang]

    def gleiche_bedeutung_ab(self, fortschritt: Fortschritt) -> None:
        """Bereitet die Suche nach Bedeutung für alle Aufgaben vor."""
        if self._bedeutung:
            self._bedeutung.gleiche_ab(BEREICH, [t.suchtext for t in self.alle()], fortschritt)


def _dateien(pfade: list[Path], fotos: bool = False):
    gesehen = set()
    for p in pfade:
        p = p.expanduser().resolve()
        if not p.exists():
            raise Fehler(txt("{p} gibt es nicht.", p=p))
        for d in sorted(p.rglob("*")) if p.is_dir() else [p]:
            # Word legt beim Bearbeiten versteckte Begleitdateien an (~$…).
            if d.is_file() and d not in gesehen and not d.name.startswith(("~$", ".")) and (d == p or d.suffix.lower() in FORMATE or (fotos and d.suffix.lower() in FOTOFORMATE)):
                gesehen.add(d)
                yield d, (p if p.is_dir() else p.parent)
