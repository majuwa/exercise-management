"""Öffnet das echte Fenster und schließt es wieder, sobald es die Oberfläche zeigt. Läuft auf dem Mac in GitHub Actions."""

import asyncio
import os
import subprocess
import sys
import tempfile
import threading

from nicegui import app

from uebungsblatt import gui

if __name__ == "__main__":
    os.environ["UEBUNGSBLATT_DATEN"] = tempfile.mkdtemp()
    gui.ein.speichere(gui.ein.Einstellungen(ordner=tempfile.mkdtemp()))
    verbunden = threading.Event()

    async def geladen(client) -> None:
        # Auf den sichtbaren Inhalt warten, nicht nur auf die Verbindung.
        for _ in range(40):
            await asyncio.sleep(0.5)
            text = await client.run_javascript("typeof Vue !== 'undefined' ? document.body.innerText : ''", timeout=10)
            if "Neues Arbeitsblatt" in text and "Passendes suchen" in text.replace("\n", " "):
                verbunden.set()
                break
        if len(sys.argv) > 1:
            await asyncio.sleep(1)
            await asyncio.to_thread(subprocess.run, ["screencapture", "-x", sys.argv[1]], check=False)
        app.shutdown()

    app.on_connect(geladen)
    waechter = threading.Timer(90, lambda: (print("Das Fenster zeigt die Oberfläche nicht."), os._exit(1)))
    waechter.daemon = True
    waechter.start()
    gui.starte()
    print("Fenster geladen." if verbunden.is_set() else "Das Fenster zeigt die Oberfläche nicht.")
    sys.stdout.flush()
    os._exit(0 if verbunden.is_set() else 1)
