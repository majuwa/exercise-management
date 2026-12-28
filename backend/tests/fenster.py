"""Öffnet das echte Fenster und schließt es wieder, sobald es die Oberfläche geladen hat. Läuft auf dem Mac in GitHub Actions."""

import os
import sys
import tempfile
import threading

from nicegui import app

from uebungsblatt import gui

if __name__ == "__main__":
    os.environ["UEBUNGSBLATT_DATEN"] = tempfile.mkdtemp()
    gui.ein.speichere(gui.ein.Einstellungen(ordner=tempfile.mkdtemp()))
    verbunden = threading.Event()

    def geladen() -> None:
        verbunden.set()
        app.shutdown()

    app.on_connect(geladen)
    waechter = threading.Timer(90, lambda: (print("Das Fenster hat sich nicht verbunden."), os._exit(1)))
    waechter.daemon = True
    waechter.start()
    gui.starte()
    print("Fenster geladen." if verbunden.is_set() else "Das Fenster hat sich nicht verbunden.")
    sys.stdout.flush()
    os._exit(0 if verbunden.is_set() else 1)
