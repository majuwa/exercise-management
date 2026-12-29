"""Bilder aus Arbeitsblättern: verkleinern, ablegen und die Marken im Text, die auf sie zeigen. Alles auf diesem Computer."""

import hashlib
import io
import re
import shutil
from pathlib import Path

from .modelle import Fehler
from .texte import txt

# So steht ein Bild im Text einer Aufgabe. An die KI geht davon nur „[Bild]“.
MARKE = re.compile(r"\[Bild:([0-9a-f]{16}\.(?:png|jpg))\]")
KLEINSTE, GROESSTE_KANTE, GROESSTE_DATEI = 40, 1600, 25_000_000


def marke(name: str) -> str:
    return f"[Bild:{name}]"


def namen(text: str) -> list[str]:
    return list(dict.fromkeys(MARKE.findall(text)))


def ohne_marken(text: str, ersatz: str = "[Bild]") -> str:
    return MARKE.sub(ersatz, text)


def merke(daten, ordner: Path) -> str | None:
    """Speichert ein Bild (Bytes oder ein Bild von Pillow) als PNG oder JPEG und gibt den Dateinamen zurück.
    None, wenn es kein lesbares Bild ist oder nur ein Zierstrich."""
    from PIL import Image, ImageOps

    try:
        if isinstance(daten, bytes):
            if len(daten) > GROESSTE_DATEI:
                return None
            bild = Image.open(io.BytesIO(daten))
            jpg = bild.format == "JPEG"
            bild = ImageOps.exif_transpose(bild)
        else:
            bild, jpg = daten, False
        if min(bild.size) < KLEINSTE:
            return None
        bild.thumbnail((GROESSTE_KANTE, GROESSTE_KANTE))
        aus = io.BytesIO()
        if jpg:
            bild.convert("RGB").save(aus, "JPEG", quality=85)
        else:
            bild.convert("RGBA" if bild.mode in ("RGBA", "LA", "P") else "RGB").save(aus, "PNG")
    except Exception:  # noqa: BLE001 - Pillow meldet kaputte Bilder auf viele Arten.
        return None
    name = f"{hashlib.sha256(aus.getvalue()).hexdigest()[:16]}.{'jpg' if jpg else 'png'}"
    ordner.mkdir(parents=True, exist_ok=True)
    if not (ordner / name).exists():
        (ordner / name).write_bytes(aus.getvalue())
    return name


def lies_datei(datei: Path, ordner: Path) -> str:
    """Ein Bild, das die Lehrkraft selbst auswählt."""
    try:
        daten = datei.expanduser().read_bytes()
    except OSError:
        raise Fehler(txt("{datei} gibt es nicht.", datei=datei)) from None
    if name := merke(daten, ordner):
        return name
    raise Fehler(txt("Dieses Bild lässt sich nicht lesen. Möglich sind zum Beispiel PNG und JPEG."))


def kopiere(namen_: list[str], quelle: Path, ziel: Path) -> None:
    """Legt die Bilder neben das Blatt, damit es vollständig bleibt, auch wenn sich die Sammlung ändert."""
    for n in namen_:
        if n and (quelle / n).is_file() and not (ziel / n).exists():
            ziel.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(quelle / n, ziel / n)
