"""Vergleicht Texte nach ihrer Bedeutung, mit einem kleinen Sprachmodell auf diesem Computer.

Das Modell macht aus jedem Text einen Vektor. Texte mit ähnlicher Bedeutung haben ähnliche Vektoren, auch wenn kein
Wort gleich ist. Das Modell wird einmal geladen; danach verlässt kein Text diesen Computer.
"""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import threading
from collections.abc import Callable, Sequence
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import httpx

from .modelle import Fehler
from .texte import txt

if TYPE_CHECKING:
    import numpy as np

Fortschritt = Callable[[str], None]


@dataclass(frozen=True)
class Modelldatei:
    pfad: str
    groesse: int
    sha256: str


@dataclass(frozen=True)
class Sprachmodell:
    name: str
    quelle: str
    dateien: tuple[Modelldatei, ...]
    vor_frage: str
    vor_text: str
    # Ähnlichkeit, ab der ein Text überhaupt passt, und Ähnlichkeit, die als voller Treffer zählt.
    unten: float
    oben: float

    @property
    def groesse(self) -> int:
        return sum(d.groesse for d in self.dateien)


# EmbeddingGemma 2, nur der Textteil, auf 4 Bit verkleinert. Lizenz: Apache 2.0. Der Stand ist fest, damit
# gespeicherte Vektoren vergleichbar bleiben. Vergleich mit anderen Modellen: tests/suchqualitaet.py
MODELL = Sprachmodell(
    name="embeddinggemma-2-q4",
    quelle="https://huggingface.co/onnx-community/embeddinggemma-2-ONNX/resolve/daa72c51243991dfcaf9f9137d2c573d8f7790c0",
    dateien=(
        Modelldatei("tokenizer.json", 32_170_510, "4d777ef5bdc1aa36227abdfb77c3e49e7b9c892d16e1b6bda41c393504828be4"),
        Modelldatei("onnx/model_q4.onnx", 490_742, "f9eeba97acddf139b8ee2ddf04bc30dceafa88de93fadf74d7644e0d61a477a9"),
        Modelldatei("onnx/model_q4.onnx_data", 174_028_800, "c3975f2d1ab7a1878ae31a7d7a9b7804a827aff3800b60dfceafce21cac3df49"),
    ),
    vor_frage="task: search result | query: ",
    vor_text="title: none | text: ",
    unten=0.66,
    oben=0.85,
)
MAX_TOKENS = 512
DATEI = "vektoren.sqlite"
_STAPEL = 16


def still(_: str) -> None:
    pass


class Bedeutung:
    """Das Modell und die gemerkten Vektoren im Datenordner."""

    def __init__(self, ordner: Path, modell: Sprachmodell = MODELL):
        self.modell = modell
        self._ordner = ordner / "modelle" / modell.name
        self._speicher = ordner / DATEI
        self._sperre = threading.Lock()
        self._geladen = None

    # --- Modell laden ---

    def vorhanden(self) -> bool:
        return all((self._ordner / Path(d.pfad).name).exists() for d in self.modell.dateien)

    def lade_modell(self, fortschritt: Fortschritt = still, transport: httpx.BaseTransport | None = None) -> None:
        """Lädt fehlende Dateien. Eine Datei bekommt ihren Namen erst, wenn sie vollständig und unverändert ist."""
        self._ordner.mkdir(parents=True, exist_ok=True)
        fertig = 0
        with httpx.Client(timeout=60, follow_redirects=True, transport=transport) as http:
            for d in self.modell.dateien:
                ziel = self._ordner / Path(d.pfad).name
                if not ziel.exists():
                    teil = ziel.with_name(ziel.name + ".teil")
                    try:
                        self._hole(http, d, teil, fertig, fortschritt)
                        teil.replace(ziel)
                    finally:
                        teil.unlink(missing_ok=True)
                fertig += d.groesse

    def _hole(self, http: httpx.Client, d: Modelldatei, teil: Path, fertig: int, fortschritt: Fortschritt) -> None:
        summe, geladen = hashlib.sha256(), 0
        try:
            with http.stream("GET", f"{self.modell.quelle}/{d.pfad}") as r, teil.open("wb") as f:
                r.raise_for_status()
                for stueck in r.iter_bytes(1 << 20):
                    f.write(stueck)
                    summe.update(stueck)
                    geladen += len(stueck)
                    fortschritt(txt("Sprachmodell wird geladen: {prozent} %", prozent=100 * (fertig + geladen) // self.modell.groesse))
        except httpx.HTTPError as e:
            raise Fehler(txt("Das Sprachmodell lässt sich nicht laden. Bitte die Internetverbindung prüfen und noch einmal versuchen.")) from e
        except OSError as e:
            raise Fehler(txt("Das Sprachmodell lässt sich nicht speichern. Vielleicht ist zu wenig Platz frei.")) from e
        if summe.hexdigest() != d.sha256:
            raise Fehler(txt("Das Sprachmodell wurde nicht vollständig geladen. Bitte noch einmal versuchen."))

    def loesche(self) -> None:
        """Gibt den Platz von Modell und Vektoren wieder frei."""
        with self._sperre:
            self._geladen = None
            shutil.rmtree(self._ordner, ignore_errors=True)
            self._speicher.unlink(missing_ok=True)

    # --- Vektoren ---

    def _rechne(self, texte: list[str]) -> np.ndarray:
        import numpy as np

        with self._sperre:
            if self._geladen is None:
                self._geladen = self._oeffne()
            zerlegen, netz = self._geladen
            teile = zerlegen.encode_batch(texte)
            alles = {"input_ids": np.array([t.ids for t in teile], np.int64), "attention_mask": np.array([t.attention_mask for t in teile], np.int64)}
            # Das Modell kann auch Bilder, Filme und Ton. Dafür gibt es hier nichts, also null Zeilen.
            leer = {e.name: np.zeros((0, e.shape[1]), np.float32) for e in netz.get_inputs() if e.name not in alles}
            v = netz.run(["sentence_embedding"], alles | leer)[0]
        return (v / np.linalg.norm(v, axis=1, keepdims=True)).astype(np.float32)

    def _oeffne(self):
        import onnxruntime
        from tokenizers import Padding, Tokenizer, Truncation

        try:
            zerlegen = Tokenizer.from_file(str(self._ordner / "tokenizer.json"))
            zerlegen.truncation, zerlegen.padding = Truncation(max_length=MAX_TOKENS), Padding()
            zerlegen = zerlegen.compile()
            netz = onnxruntime.InferenceSession(self._ordner / next(Path(d.pfad).name for d in self.modell.dateien if d.pfad.endswith(".onnx")),
                                                providers=["CPUExecutionProvider"])
        except Exception as e:
            raise Fehler(txt("Das Sprachmodell lässt sich nicht öffnen. Schalte die Suche nach Bedeutung unter Einstellungen aus und wieder ein.")) from e
        return zerlegen, netz

    def _db(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._speicher)
        db.execute("create table if not exists vektor (modell text, bereich text, summe blob, werte blob not null, primary key (modell, bereich, summe)) without rowid")
        return db

    def vektoren(self, bereich: str, texte: Sequence[str], fortschritt: Fortschritt = still) -> np.ndarray:
        """Ein Vektor je Text. Neue Texte werden berechnet und gemerkt."""
        import numpy as np

        summen = [hashlib.sha256(t.encode()).digest() for t in texte]
        with closing(self._db()) as db:
            bekannt = dict(db.execute("select summe, werte from vektor where modell = ? and bereich = ?", (self.modell.name, bereich)))
            # Ähnlich lange Texte gemeinsam rechnen spart Zeit, denn kurze werden auf die Länge des längsten aufgefüllt.
            neu = sorted({s: t for s, t in zip(summen, texte, strict=True) if s not in bekannt}.items(), key=lambda x: len(x[1]))
            for i in range(0, len(neu), _STAPEL):
                stapel = neu[i:i + _STAPEL]
                werte = self._rechne([self.modell.vor_text + t for _, t in stapel])
                zeilen = {s: w.tobytes() for (s, _), w in zip(stapel, werte, strict=True)}
                with db:
                    db.executemany("insert or replace into vektor values (?, ?, ?, ?)", [(self.modell.name, bereich, s, w) for s, w in zeilen.items()])
                bekannt |= zeilen
                fortschritt(txt("Texte werden verglichen: {fertig} von {gesamt}", fertig=i + len(stapel), gesamt=len(neu)))
        return np.array([np.frombuffer(bekannt[s], np.float32) for s in summen])

    def gleiche_ab(self, bereich: str, texte: Sequence[str], fortschritt: Fortschritt = still) -> None:
        """Berechnet fehlende Vektoren und vergisst die von Texten, die es nicht mehr gibt."""
        self.vektoren(bereich, texte, fortschritt)
        self.vergiss(bereich, texte)

    def vergiss(self, bereich: str, ausser: Sequence[str] = ()) -> None:
        if not self._speicher.exists():
            return
        bleibt = {hashlib.sha256(t.encode()).digest() for t in ausser}
        with closing(self._db()) as db, db:
            weg = [(bereich, s) for (s,) in db.execute("select summe from vektor where bereich = ?", (bereich,)) if s not in bleibt]
            db.executemany("delete from vektor where bereich = ? and summe = ?", weg)

    def naehe(self, bereich: str, frage: str, texte: Sequence[str]) -> list[float]:
        """Wie gut jeder Text zur Frage passt: 0 gar nicht, 1 sehr gut."""
        if not texte:
            return []
        q = self._rechne([self.modell.vor_frage + frage])[0]
        m = self.modell
        return [min(max((float(c) - m.unten) / (m.oben - m.unten), 0.0), 1.0) for c in self.vektoren(bereich, texte) @ q]
