"""Texterkennung für Fotos und Scans, ganz auf diesem Computer: auf dem Mac mit der Erkennung des Systems (Apple Vision),
sonst mit Tesseract, falls es installiert ist."""

import io
import shutil
import subprocess
import sys
import tempfile
from functools import cache
from pathlib import Path

from .modelle import Fehler
from .texte import txt


@cache
def _vision():
    if sys.platform != "darwin":
        return None
    try:
        import objc
        import Vision
    except ImportError:
        return None
    return objc, Vision


def verfuegbar() -> bool:
    return bool(_vision() or shutil.which("tesseract"))


def lies(daten: bytes) -> str:
    """Der Text eines Bildes (PNG, JPEG, auf dem Mac auch HEIC), Zeile für Zeile."""
    if _vision():
        return "\n".join(ordne(_kaesten(daten)))
    if shutil.which("tesseract"):
        return _tesseract(daten)
    if sys.platform == "darwin":
        raise Fehler(txt("Die Texterkennung des Mac fehlt. Bitte die App neu installieren."))
    raise Fehler(txt("Für Fotos und Scans muss Tesseract mit deutscher Sprache installiert sein (nur außerhalb des Mac)."))


def _kaesten(daten: bytes) -> list[tuple[float, float, float, str]]:
    """(links, Mitte von oben, Höhe, Text) je erkanntem Textstück, alles als Anteil der Seite."""
    objc, Vision = _vision()
    with objc.autorelease_pool():
        anfrage = Vision.VNRecognizeTextRequest.alloc().init()
        anfrage.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        anfrage.setRecognitionLanguages_(["de-DE", "en-US"])
        anfrage.setUsesLanguageCorrection_(True)
        leser = Vision.VNImageRequestHandler.alloc().initWithData_options_(daten, None)
        gelungen, fehler = leser.performRequests_error_([anfrage], None)
        if not gelungen:
            raise Fehler(txt("Dieses Bild lässt sich nicht lesen: {grund}", grund=str(fehler)))
        aus = []
        for fund in anfrage.results() or []:
            kasten = fund.boundingBox()
            # Vision zählt von unten.
            aus.append((float(kasten.origin.x), 1 - float(kasten.origin.y) - float(kasten.size.height) / 2, float(kasten.size.height),
                        str(fund.topCandidates_(1)[0].string())))
    return aus


def ordne(kaesten: list[tuple[float, float, float, str]]) -> list[str]:
    """Setzt Textstücke zu Zeilen zusammen, von oben nach unten und in der Zeile von links nach rechts.
    So bleibt „1.“ bei seinem Text, auch wenn beides einzeln erkannt wurde."""
    zeilen: list[list[tuple[float, float, float, str]]] = []
    for k in sorted(kaesten, key=lambda k: k[1]):
        if zeilen and abs(k[1] - zeilen[-1][0][1]) < min(k[2], zeilen[-1][0][2]) * 0.6:
            zeilen[-1].append(k)
        else:
            zeilen.append([k])
    return [" ".join(k[3] for k in sorted(z)) for z in zeilen]


def _tesseract(daten: bytes) -> str:
    from PIL import Image, ImageOps

    with tempfile.TemporaryDirectory(prefix="uebungsblatt-") as tmp:
        datei = Path(tmp) / "seite.png"
        try:
            ImageOps.exif_transpose(Image.open(io.BytesIO(daten))).save(datei)
        except Exception as e:
            raise Fehler(txt("Dieses Bild lässt sich nicht lesen. HEIC-Fotos gehen nur auf dem Mac.")) from e
        try:
            r = subprocess.run(["tesseract", str(datei), "stdout", "-l", "deu+eng"], check=True, capture_output=True, timeout=180)
        except (subprocess.SubprocessError, OSError) as e:
            raise Fehler(txt("Die Texterkennung mit Tesseract ist fehlgeschlagen. Ist die deutsche Sprache (deu) installiert?")) from e
    return r.stdout.decode("utf-8", errors="replace")
