import ast
from pathlib import Path

import pytest

import uebungsblatt
from uebungsblatt import dienst, erzeugen
from uebungsblatt import einstellungen as ein
from uebungsblatt.modelle import Fehler

OBERFLAECHEN = {"cli", "gui"}


def _importe(datei: Path) -> set[str]:
    """Module dieses Pakets, die eine Datei importiert."""
    namen = set()
    for k in ast.walk(ast.parse(datei.read_text("utf-8"))):
        if isinstance(k, ast.ImportFrom) and k.level:
            namen |= {k.module} if k.module else {a.name for a in k.names}
    return namen


def test_nur_die_kommandozeile_kennt_das_fenster():
    # „uebung start“ öffnet das Fenster. Sonst kennt kein Modul eine der beiden Oberflächen.
    kennt = {(d.stem, m) for d in Path(uebungsblatt.__file__).parent.glob("*.py") if d.stem != "__main__" for m in _importe(d) & OBERFLAECHEN}
    assert kennt == {("cli", "gui")}


def test_fehlendes_layout_kostet_nichts(umgebung, material, anbieter):
    e = ein.lade()
    z = dienst.zugang(e)
    v = erzeugen.plane(e, z, "Brüche", fach="M", klasse="6", niveaus=["G"], anzahl=1)
    with pytest.raises(Fehler, match="Layout"):
        dienst.erstelle(e, v, z, "weg")
    assert not anbieter.gesendet
