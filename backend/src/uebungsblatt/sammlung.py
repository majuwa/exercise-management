"""Die Sammlung eingelesener Arbeitsblätter. Die Dateien bleiben, wo sie sind; gespeichert wird nur ihr Text."""

import hashlib
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .auftrag import Angaben
from .einlesen import FORMATE, lies_text, teile
from .modelle import Fehler, Herkunft
from .suche import rangfolge
from .texte import txt

_SCHEMA = """
create table if not exists datei (
  id integer primary key, pfad text unique not null, pruefsumme text not null,
  herkunft text not null, fach text not null, klasse text not null);
create table if not exists aufgabe (
  id integer primary key, datei integer not null references datei(id) on delete cascade,
  nr integer not null, titel text not null, text text not null);
"""


@dataclass(frozen=True)
class Treffer:
    id: int
    pfad: Path
    herkunft: Herkunft
    fach: str
    klasse: str
    titel: str
    text: str
    wert: float = 0


@dataclass
class Bericht:
    neu: int = 0
    unveraendert: int = 0
    aufgaben: int = 0
    ohne_herkunft: int = 0
    gesperrt: int = 0
    fehler: list[tuple[Path, str]] = None  # type: ignore[assignment]

    def __post_init__(self):
        self.fehler = []


class Sammlung:
    def __init__(self, datei: Path):
        datei.parent.mkdir(parents=True, exist_ok=True)
        self._datei = datei
        with closing(self._db()) as db:
            db.executescript(_SCHEMA)

    def _db(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._datei)
        db.execute("pragma foreign_keys = on")
        return db

    def einlesen(self, pfade: list[Path], herkunft: Herkunft | None, fach: str | None, klasse: str | None) -> Bericht:
        """Liest Dateien und ganze Ordner. Unveränderte Dateien werden übersprungen, Angaben aber übernommen.
        Es gelten die übergebenen Angaben, sonst die aus uebung.toml. Ohne Angabe gilt neues Material als Verlagsmaterial.
        Was in uebung.toml als Verlagsmaterial steht, bleibt es auch, wenn für den ganzen Ordner etwas anderes übergeben wird."""
        b = Bericht()
        angaben = Angaben()
        with closing(self._db()) as db:
            for pfad, wurzel in _dateien(pfade):
                a = angaben.fuer(pfad, wurzel)
                gesperrt = a.herkunft == "verlag" and herkunft not in (None, "verlag")
                b.gesperrt += gesperrt
                h, fa, kl = "verlag" if gesperrt else herkunft or a.herkunft, fach or a.fach, klasse or a.klasse
                b.ohne_herkunft += h is None
                try:
                    summe = hashlib.sha256(pfad.read_bytes()).hexdigest()
                    alt = db.execute("select id, pruefsumme from datei where pfad = ?", (str(pfad),)).fetchone()
                    gleich = alt is not None and alt[1] == summe
                    aufgaben = [] if gleich else teile(lies_text(pfad))
                except (Fehler, OSError) as e:
                    b.fehler.append((pfad, str(e)))
                    continue
                with db:
                    if alt is None:
                        did = db.execute("insert into datei (pfad, pruefsumme, herkunft, fach, klasse) values (?, ?, ?, ?, ?)",
                                         (str(pfad), summe, h or "verlag", fa or "", kl or "")).lastrowid
                    else:
                        did = alt[0]
                        db.execute("update datei set pruefsumme = ?, herkunft = coalesce(?, herkunft), fach = coalesce(?, fach), klasse = coalesce(?, klasse) where id = ?",
                                   (summe, h, fa, kl, did))
                    if gleich:
                        b.unveraendert += 1
                        continue
                    db.execute("delete from aufgabe where datei = ?", (did,))
                    db.executemany("insert into aufgabe (datei, nr, titel, text) values (?, ?, ?, ?)",
                                   [(did, i, titel, text) for i, (titel, text) in enumerate(aufgaben, 1)])
                b.neu += 1
                b.aufgaben += len(aufgaben)
        return b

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
            return [Treffer(z[0], Path(z[1]), *z[2:]) for z in db.execute(
                "select a.id, d.pfad, d.herkunft, d.fach, d.klasse, a.titel, a.text from aufgabe a join datei d on d.id = a.datei "
                "where (? = '' or d.fach = '' or lower(d.fach) = lower(?)) and (? = '' or d.klasse = '' or d.klasse = ?) order by d.pfad, a.nr",
                (fach, fach, klasse, klasse))]

    def suche(self, frage: str, fach: str = "", klasse: str = "") -> list[Treffer]:
        alle = self.alle(fach, klasse)
        return [Treffer(**{**alle[i].__dict__, "wert": w}) for i, w in rangfolge(frage, [f"{t.pfad.stem} {t.titel} {t.text}" for t in alle])]


def _dateien(pfade: list[Path]):
    gesehen = set()
    for p in pfade:
        p = p.expanduser().resolve()
        if not p.exists():
            raise Fehler(txt("{p} gibt es nicht.", p=p))
        for d in sorted(p.rglob("*")) if p.is_dir() else [p]:
            # Word legt beim Bearbeiten versteckte Begleitdateien an (~$…).
            if d.is_file() and d not in gesehen and not d.name.startswith(("~$", ".")) and (d == p or d.suffix.lower() in FORMATE):
                gesehen.add(d)
                yield d, (p if p.is_dir() else p.parent)
