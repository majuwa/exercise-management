# uebung: neue Arbeitsblätter aus vorhandenen

Liest vorhandene Arbeitsblätter ein und erzeugt daraus neue, passend zum Bildungsplan, als PDF für die Niveaus G, M und E mit getrennten Lösungen.

## Installieren (Mac)

Im Terminal, einmalig:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh     # Python-Werkzeug uv, danach das Terminal neu öffnen
uv tool install "git+https://github.com/majuwa/exercise-management#subdirectory=backend"
```

Für alte `.ppt`-Dateien braucht es außerdem [LibreOffice](https://www.libreoffice.org). Alte `.doc`-Dateien gehen auf dem Mac auch ohne.

## Oberfläche

```sh
uebung start
```

Es öffnet sich ein eigenes Fenster (macOS mit Safari 17.2 oder neuer):

1. **Einstellungen:** Bildungsplan laden und den API-Schlüssel eintragen.
2. **Sammlung:** den Ordner mit deinen Arbeitsblättern wählen, Herkunft angeben und einlesen.
3. **Neues Blatt:** Wunsch eingeben und auf „Passendes suchen“ klicken. Standards und Vorlagen lassen sich an- und abwählen, und die Kosten stehen daneben.
4. **Arbeitsblätter:** Vorschau ansehen, Aufgaben bearbeiten oder löschen und die PDFs öffnen.

Falls das Fenster nicht aufgeht, öffnet `uebung start --browser` dasselbe im Browser.

## Kommandozeile

```sh
uebung schluessel eden                      # API-Schlüssel eingeben, landet im Schlüsselbund
uebung plan laden M --fassung V2            # Bildungsplan Mathematik laden
uebung einlesen ~/Documents/Mathe --herkunft eigen --fach M --klasse 6
uebung neu "Bruchrechnung, Thema Fußball" --fach M --klasse 6
```

Vor dem Senden zeigt `uebung neu`, welche Standards und Vorlagen es gefunden hat und was die Anfrage kostet. Das Ergebnis liegt in `~/Unterricht/material/<Titel>/`.

## Ordner mit Datei

Statt Fach, Klasse und Herkunft jedes Mal einzutippen, kann im Ordner eine `uebung.toml` liegen:

```sh
uebung vorbereiten ~/Documents/Mathe        # legt die Datei zum Ausfüllen an
uebung los ~/Documents/Mathe                # liest den Ordner ein und erzeugt alle Blätter
```

```toml
fach = "M"
klasse = "6"
herkunft = "eigen"

[[blatt]]
wunsch = "Bruchrechnung, Thema Fußball"

[[blatt]]
wunsch = "Flächeninhalt von Rechtecken"
niveau = "GM"
anzahl = 3
```

Unterordner können eine eigene `uebung.toml` haben, zum Beispiel mit `herkunft = "verlag"` für Seiten aus dem Schulbuch.

| Befehl | Zweck |
|---|---|
| `uebung neu … --vorschau` | zeigt die ganze Anfrage, sendet nichts |
| `uebung neu … --standard "3.1.1 (16)" --aufgabe 12` | Standard oder Vorlage selbst bestimmen |
| `uebung sammlung brüche` | Aufgaben in der Sammlung suchen |
| `uebung plan suchen "Flächeninhalt" --fach M` | Standards suchen |
| `uebung pdf ORDNER` | PDFs neu setzen, nachdem `blatt.json` geändert wurde |
| `uebung einstellen --limit 5` | Monatsgrenze, Anbieter, Modell, Ordner |

## Herkunft

Ohne `--herkunft eigen` oder `--herkunft offen` gilt eine Datei als Verlagsmaterial. Ihr Text wird dann nie an die KI gesendet.

## Eigene Layouts

```sh
uebung layout neu schule                    # kopiert das Standardlayout nach ~/Unterricht/layouts/schule
uebung pdf ORDNER --layout schule
uebung einstellen --layout schule           # ab jetzt immer
```

Das Aussehen steht in `layout.typ`, geschrieben in [Typst](https://typst.app/docs). Schrift, Farben, Kopfzeile und Aufteilung lassen sich dort ändern, und Bilder wie ein Schullogo legt man in denselben Ordner.

## Entwicklung

```sh
cd backend
uv sync
uv run pytest
uv run ruff check
```
