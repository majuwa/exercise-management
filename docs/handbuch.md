# Handbuch

Mit „Übungsblatt“ erstellst du neue Arbeitsblätter aus deinen vorhandenen Arbeitsblättern und dem Bildungsplan Baden-Württemberg. Du beschreibst, was entstehen soll, und bekommst je ein PDF für die Niveaus G, M und E und ein PDF mit allen Lösungen.

**Inhalt:** [Das brauchst du](#das-brauchst-du) · [Installieren](#installieren) · [Einmal einrichten](#einmal-einrichten) · [Ein Arbeitsblatt erstellen](#ein-arbeitsblatt-erstellen) · [Datenschutz und Urheberrecht](#datenschutz-und-urheberrecht) · [Kosten](#kosten) · [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt) · [Für Fortgeschrittene](#für-fortgeschrittene)

> **Prüfe jedes Blatt vor dem Einsatz.** Die Aufgaben und Lösungen schreibt eine KI, und sie macht Fehler. Die App rechnet nur einfache Rechenaufgaben selbst nach.

## Das brauchst du

- einen Mac mit Safari 17.2 oder neuer
- Internet
- ein Konto mit etwas Guthaben bei [Eden AI](https://app.edenai.run/) oder [OpenRouter](https://openrouter.ai/). Diese Dienste leiten deine Anfrage an die KI weiter. Voreingestellt ist Eden AI.
- eigene Arbeitsblätter als PDF, Word, PowerPoint oder Text. Es geht auch ohne, dann entstehen die Aufgaben nur aus Bildungsplan und Beschreibung.

## Installieren

Die App gibt es noch nicht zum Doppelklicken. Du brauchst einmal das Programm **Terminal**. Öffne es mit ⌘ + Leertaste, tippe „Terminal“ und drücke die Eingabetaste.

1. Kopiere diese Zeile ins Terminal und drücke die Eingabetaste:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Schließe das Terminal und öffne es neu.
3. Kopiere diese Zeile ins Terminal und drücke die Eingabetaste:

   ```sh
   uv tool install "git+https://github.com/majuwa/exercise-management#subdirectory=backend"
   ```

   Fragt macOS nach den „Befehlszeilen-Entwicklertools“, klicke auf **Installieren** und gib die Zeile danach noch einmal ein.

4. Starte die App:

   ```sh
   uebung start
   ```

Es öffnet sich ein eigenes Fenster. Lass das Terminal offen, solange du mit der App arbeitest.

![Das Fenster beim ersten Start](bilder/1-start.png)

**Aktualisieren:** `uv tool upgrade uebungsblatt`
**Entfernen:** `uv tool uninstall uebungsblatt`. Deine Arbeitsblätter bleiben erhalten.

## Einmal einrichten

### 1. Bildungsplan laden

1. Klicke links auf **Einstellungen** und dann auf **Fächerliste holen**.
2. Wähle dein Fach. In Klammern steht die Fassung, zum Beispiel V2. Gibt es mehrere, gilt für deine Klasse die Fassung, die auch auf [bildungsplaene-bw.de](https://www.bildungsplaene-bw.de) für sie steht.
3. Klicke auf **Laden**. Das kostet nichts.

![Einstellungen mit geladenem Bildungsplan](bilder/2-einstellungen.png)

### 2. API-Schlüssel eintragen

Der API-Schlüssel ist eine Art Passwort, mit dem die App dein Guthaben nutzen darf.

1. Melde dich bei [Eden AI](https://app.edenai.run/) an und lade im Bereich für die Abrechnung (Billing) Guthaben auf.
2. Öffne die Seite [API Keys](https://app.edenai.run/settings/api-keys), lege einen Schlüssel an und kopiere ihn.
3. Füge ihn in der App unter **Einstellungen** bei **API-Schlüssel** ein.
4. Prüfe die Monatsgrenze. Voreingestellt sind 5 US-Dollar.
5. Klicke auf **Speichern**. Das Feld ist danach wieder leer. Der Schlüssel liegt jetzt im Schlüsselbund deines Macs.

Bei OpenRouter findest du die Schlüssel unter [openrouter.ai/keys](https://openrouter.ai/keys). Wähle in der App dann **OpenRouter**.

### 3. Arbeitsblätter einlesen

1. Klicke auf **Sammlung** und dann auf **Ordner wählen**.
2. Wähle bei **Herkunft**, woher das Material stammt:

   | Herkunft | Bedeutung | Geht an die KI? |
   |---|---|---|
   | Selbst erstellt | Du hast es selbst geschrieben. | ja, wenn du es als Vorlage nutzt |
   | Freie Lizenz (OER) | Die Lizenz erlaubt die Weiterverwendung. | ja, wenn du es als Vorlage nutzt |
   | Verlagsmaterial | Schulbuch, Arbeitsheft, gekaufte Blätter | nein, nie |
   | wie in uebung.toml | Du hast nichts ausgewählt. Neues Material gilt als Verlagsmaterial, außer eine [uebung.toml](#ordner-mit-uebungtoml) sagt etwas anderes. | je nach Datei |

3. Trage, wenn du magst, Fach und Klasse ein, zum Beispiel `M` und `6`. Dann tauchen die Blätter nur dort als Vorlage auf.
4. Klicke auf **Einlesen**.

![Sammlung mit eingelesenen Aufgaben](bilder/3-sammlung.png)

Die App teilt jede Datei in einzelne Aufgaben. Deine Dateien bleiben, wo sie sind, und werden nicht verändert. Hast du später Dateien ergänzt oder geändert, lies den Ordner einfach noch einmal ein.

## Ein Arbeitsblatt erstellen

### 1. Beschreiben

Klicke auf **Neues Blatt** und schreibe, was entstehen soll. Ein klares Thema hilft beim Suchen, zum Beispiel „Bruchrechnung, Thema Fußball“. Wähle Fach, Klasse, Zahl der Aufgaben und Niveaus. Klicke dann auf **Passendes suchen**.

![Wunsch eingeben](bilder/4-wunsch.png)

### 2. Auswahl prüfen

Die App schlägt Standards aus dem Bildungsplan und passende Aufgaben aus deiner Sammlung vor. Die besten sind schon angekreuzt. Ändere die Auswahl, wenn etwas nicht passt. Bis hierher wurde nichts an die KI gesendet.

![Vorgeschlagene Standards und Vorlagen](bilder/5-auswahl.png)

- Fährst du mit der Maus über eine Vorlage, siehst du ihren Text.
- Graue Vorlagen sind Verlagsmaterial und lassen sich nicht ankreuzen.
- Neben dem Knopf stehen die geschätzten und die höchsten Kosten.
- Unter **Was wird gesendet?** steht deine Anfrage im vollen Wortlaut. Dazu kommen nur noch feste Regeln für die KI.

Klicke auf **Arbeitsblatt erzeugen**. Das kann eine Weile dauern.

### 3. Ansehen und prüfen

Danach öffnet sich das fertige Blatt. Mit **G**, **M** und **E** wechselst du das Niveau, mit **Lösungen** siehst du die Lösungen.

![Vorschau mit dem Hinweis auf ein falsches Ergebnis](bilder/6-vorschau.png)

Steht oben in Rot „Ergebnis stimmt nicht“, hat die App beim Nachrechnen einen Fehler gefunden. Im Bild ist es Teilaufgabe b der ersten Aufgabe auf Niveau G. Textaufgaben kann die App nicht nachrechnen. Kein roter Hinweis heißt also nicht, dass alles stimmt.

### 4. Verbessern

Der Stift öffnet eine Aufgabe zum Bearbeiten, der Papierkorb löscht sie für alle Niveaus.

![Eine Aufgabe bearbeiten](bilder/7-bearbeiten.png)

| Du möchtest | Du schreibst |
|---|---|
| einen Bruch | `$\frac{3}{8}$` |
| eine Hochzahl | `$x^2$` |
| ein Malzeichen | `$3 \cdot 4$` |
| ein Kästchen für das Ergebnis | `___` (drei Unterstriche) |
| Linien zum Schreiben | eine Zahl bei **Schreiblinien je Teilaufgabe** |

Im Beispiel ist die Lösung von b) falsch. Richtig ist `$\frac{1}{2}$`. Klicke auf **Aufgabe speichern**, dann werden alle PDFs neu erstellt. Das kostet nichts.

### 5. Drucken

Klicke auf **Ordner mit PDFs öffnen**. Dort liegen `G.pdf`, `M.pdf`, `E.pdf` und `Lösungen.pdf`. Du findest sie auch im Finder unter `Unterricht/material/` in deinem Benutzerordner.

## Datenschutz und Urheberrecht

- **An die KI gehen nur:** dein Wunsch, Fach, Klasse, Niveaus, Zahl der Aufgaben, die angekreuzten Standards und Vorlagen und feste Regeln für die KI. Sie gehen an den Dienst, den du gewählt hast.
- **Schreibe nichts über Schülerinnen und Schüler in den Wunsch.** Sieh auch bei den Vorlagen nach, ob Namen darin stehen. Die App entfernt sie nicht.
- **Verlagsmaterial** bleibt auf deinem Mac. Das klappt nur, wenn die Herkunft stimmt. Wähle „Selbst erstellt“ nicht für einen Ordner, in dem auch Schulbuchseiten liegen.
- **Eden AI:** Die App bietet nur Modelle an, die laut Eden AI in der EU laufen. **OpenRouter:** Die App verlangt Anbieter, die Eingaben laut OpenRouter nicht für eigene Zwecke speichern. Das kann auch außerhalb der EU sein.
- Kläre mit deiner Schule, ob du einen solchen Dienst dienstlich nutzen darfst.

## Kosten

Bildungsplan, Einlesen, Suchen, Bearbeiten und PDFs kosten nichts. Nur **Arbeitsblatt erzeugen** kostet Geld. Die App schätzt im Beispiel oben etwa 0,06 US-Cent. Fehlen in der Antwort Aufgaben, fragt sie höchstens einmal nach.

Könnte eine Anfrage die Monatsgrenze überschreiten, wird sie nicht gesendet. Den Verbrauch siehst du unter **Einstellungen**. Genau dieselbe Anfrage kostet beim zweiten Mal nichts, bringt aber auch dasselbe Blatt. Für neue Aufgaben ändere den Wunsch ein wenig.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| `command not found: uv` oder `uebung` | Schließe das Terminal und öffne es neu. Hilft das nicht, gib `uv tool update-shell` ein und öffne es noch einmal neu. |
| Das Fenster geht nicht auf oder bleibt leer. | `uebung start --browser` öffnet die App im Browser. Den Knopf **Ordner wählen** gibt es dort nicht. Tippe den Ordner ein, zum Beispiel `~/Documents/Mathe`. |
| „Kein lesbarer Text gefunden“ | Die Datei ist wahrscheinlich ein Scan oder Foto. Das kann die App noch nicht lesen. |
| Eine alte `.ppt`-Datei wird nicht gelesen. | Installiere [LibreOffice](https://www.libreoffice.org) oder speichere die Datei als `.pptx`. |
| Meine Aufgabe erscheint nicht als Vorlage. | Prüfe unter **Sammlung** Fach und Klasse. Nenne im Wunsch ein Wort, das in der Aufgabe vorkommt. |
| Eine Vorlage ist grau, obwohl sie von mir ist. | Lies die Datei noch einmal mit der Herkunft „Selbst erstellt“ ein. |
| „hat den Schlüssel nicht angenommen“ | Kopiere den Schlüssel noch einmal. Prüfe, ob in der App der richtige Dienst gewählt ist. |
| Mein Fach fehlt in der Liste. | Manche Fassungen gibt es nur als PDF. Sie lassen sich noch nicht laden. |

Bilder und Zeichnungen aus deinen Blättern übernimmt die App nicht, und sie kann auch keine erzeugen.

## Für Fortgeschrittene

Alles geht auch ohne Fenster im Terminal. `uebung --help` zeigt alle Befehle und `uebung neu --help` die Angaben zu einem Befehl.

```sh
uebung schluessel eden                      # API-Schlüssel eingeben
uebung plan faecher                         # Kürzel und Fassungen aller Fächer
uebung plan laden M --fassung V2            # Bildungsplan Mathematik laden
uebung einlesen ~/Documents/Mathe --herkunft eigen --fach M --klasse 6
uebung neu "Bruchrechnung, Thema Fußball" --fach M --klasse 6
```

| Befehl | Zweck |
|---|---|
| `uebung neu … --vorschau` | zeigt die Anfrage, sendet nichts |
| `uebung neu … --frisch` | erzeugt auch bei gleicher Anfrage ein neues Blatt |
| `uebung neu … --standard "3.1.1 (16)" --aufgabe 12` | bestimmt Standard und Vorlage selbst |
| `uebung sammlung brüche` | sucht Aufgaben und zeigt ihre Nummern |
| `uebung entfernen ORDNER` | nimmt Dateien aus der Sammlung, löscht sie aber nicht |
| `uebung plan suchen "Flächeninhalt" --fach M` | sucht Standards |
| `uebung pdf ORDNER` | erstellt die PDFs eines Blatts neu |
| `uebung modelle` | zeigt KI-Modelle mit Preis |
| `uebung einstellen --modell NAME` | wählt ein anderes Modell |
| `uebung einstellen --ordner ORDNER` | speichert Arbeitsblätter woanders als in `~/Unterricht` |

### Ordner mit uebung.toml

Eine Datei `uebung.toml` im Ordner merkt sich Fach, Klasse und Herkunft und kann gleich mehrere Blätter bestellen.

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

Die Angaben gelten auch für Unterordner. Ein Unterordner kann eine eigene Datei haben, zum Beispiel mit `herkunft = "verlag"` für Seiten aus dem Schulbuch. Vor jedem Blatt fragt `uebung los`, ob es die Anfrage senden soll.

### Eigenes Layout

```sh
uebung layout neu schule                    # legt ~/Unterricht/layouts/schule an
uebung pdf ORDNER --layout schule           # probiert es an einem fertigen Blatt aus
uebung einstellen --layout schule           # gilt ab jetzt immer
```

Schrift, Farben, Kopfzeile und Aufteilung stehen in `layout.typ`, geschrieben in der Satzsprache [Typst](https://typst.app/docs). Ein Schullogo legst du in denselben Ordner und fügst es mit `#image("logo.png", width: 2cm)` ein. Im Fenster wählst du das Layout unter **Einstellungen**.
