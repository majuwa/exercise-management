# uebung: neue Arbeitsblätter aus vorhandenen

Liest vorhandene Arbeitsblätter ein und erzeugt daraus neue, passend zum Bildungsplan, als PDF für die Niveaus G, M und E mit getrennten Lösungen. Erzeugt auf demselben Weg Klassenarbeiten mit Punkten und Notenschlüssel und Folien als PowerPoint und PDF. Macht aus fertigen Blättern zweite Gruppen, Übungsblätter und Fassungen in einfacher Sprache, speichert als Word und liest auch Fotos und Scans. Auf Wunsch prüft eine KI das Ergebnis samt Lösungen.

- **[Handbuch](../docs/handbuch.md):** installieren, einrichten, Arbeitsblätter erstellen, mit Bildern ([English version](../docs/user-guide.md))
- **[Entwicklerhandbuch](../docs/developer-guide.md):** Architektur, Entscheidungen, Tests (Englisch)

```sh
uv sync                         # Entwicklungsumgebung
uv run pytest
uv run ruff check
uv run uebung start             # die App mit deinen eigenen Einstellungen
uv run python tests/demo.py     # Oberfläche mit Beispielen und nachgestellter KI
```
