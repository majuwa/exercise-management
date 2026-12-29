# Handbuch

**Deutsch** · [English](user-guide.md)

Mit „Übungsblatt“ erstellst du neue Arbeitsblätter aus deinen vorhandenen Arbeitsblättern und dem Bildungsplan Baden-Württemberg. Du beschreibst, was entstehen soll, und bekommst je ein PDF für die Niveaus G, M und E und ein PDF mit allen Lösungen. Auf demselben Weg entstehen [Klassenarbeiten](#eine-klassenarbeit-erstellen) mit Punkten und Notenschlüssel und [Folien](#folien-erstellen) für eine Stunde, als PowerPoint und PDF.

**Inhalt:** [Überblick](#überblick) · [Das brauchst du](#das-brauchst-du) · [Installieren](#installieren) · [Einmal einrichten](#einmal-einrichten) · [Ein Arbeitsblatt erstellen](#ein-arbeitsblatt-erstellen) · [Eine Klassenarbeit erstellen](#eine-klassenarbeit-erstellen) · [Folien erstellen](#folien-erstellen) · [Bilder und Zeichnungen](#bilder-und-zeichnungen) · [Mehr daraus machen](#aus-einem-fertigen-blatt-mehr-machen) · [Word](#als-word-speichern) · [Ganze Stunde](#eine-ganze-stunde-erstellen) · [KI-Prüfung](#von-der-ki-prüfen-lassen) · [Datenschutz und Urheberrecht](#datenschutz-und-urheberrecht) · [Kosten](#kosten) · [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt) · [Für Fortgeschrittene](#für-fortgeschrittene)

> **Prüfe jedes Blatt vor dem Einsatz.** Die Aufgaben und Lösungen schreibt eine KI, und sie macht Fehler. Die App rechnet nur einfache Rechenaufgaben selbst nach.
>
> Die App ist nur mit einer nachgestellten KI getestet. Wie gut die Aufgaben werden und was sie wirklich kosten, ist offen. Beginne mit einem kleinen Guthaben.

## Überblick

So entsteht ein Arbeitsblatt:

1. **Sammlung:** Die App liest deine Arbeitsblätter ein und teilt sie in einzelne Aufgaben.
2. **Wunsch:** Du schreibst, was entstehen soll, und wählst Fach, Klasse und Niveaus.
3. **Auswahl:** Die App sucht dazu Standards aus dem Bildungsplan und ähnliche Aufgaben aus deiner Sammlung. Du siehst den Preis und änderst die Auswahl, wenn etwas nicht passt.
4. **Erzeugen:** Die KI schreibt neue Aufgaben mit Lösungen. Deine Aufgaben dienen ihr als Vorbild.
5. **Prüfen:** Wenn du möchtest, [prüft die KI das Ergebnis](#von-der-ki-prüfen-lassen). Du siehst dir das Blatt an, verbesserst einzelne Aufgaben und druckst die PDFs.

Einlesen, Suchen und PDFs laufen auf deinem Mac, auch die [Suche nach Bedeutung](#4-suche-nach-bedeutung-einschalten-freiwillig). Nur beim Erzeugen und bei der KI-Prüfung geht eine Anfrage an die KI.

## Das brauchst du

- einen Mac mit Safari 17.2 oder neuer (nachsehen: Safari öffnen, dann oben im Menü **Safari > Über Safari**)
- Internet
- ein Konto mit etwas Guthaben bei [Eden AI](https://app.edenai.run/) oder [OpenRouter](https://openrouter.ai/). Diese Dienste leiten deine Anfrage an die KI weiter. Voreingestellt ist Eden AI.
- eigene Arbeitsblätter als PDF, Word, PowerPoint oder Text, auch als Fotos oder Scans. Es geht auch ohne, dann entstehen die Aufgaben nur aus Bildungsplan und Beschreibung.

## Installieren

Die App gibt es noch nicht zum Doppelklicken. Du brauchst einmal das Programm **Terminal**. Öffne es mit ⌘ + Leertaste, tippe „Terminal“ und drücke die Eingabetaste. Englischer Text darin ist normal. Ein Befehl ist fertig, wenn wieder eine leere Eingabezeile erscheint.

1. Kopiere diese Zeile ins Terminal und drücke die Eingabetaste:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Das installiert das Hilfsprogramm „uv“, das danach die App lädt.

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

Es öffnet sich ein eigenes Fenster. Lass das Terminal offen, solange du mit der App arbeitest. Beim nächsten Mal brauchst du nur Schritt 4.

![Das Fenster beim ersten Start](bilder/1-start.png)

- **Aktualisieren:** `uv tool upgrade uebungsblatt`
- **Entfernen:** `uv tool uninstall uebungsblatt`. Deine Arbeitsblätter bleiben erhalten. Auch die Texte der Sammlung und das Sprachmodell unter `~/Library/Application Support/uebungsblatt-cli` und der Schlüssel im Schlüsselbund bleiben, bis du sie löschst.

## Einmal einrichten

Die App spricht auch Englisch. Das stellst du unter **Einstellungen** bei **Sprache / Language** um. Die Arbeitsblätter bleiben deutsch.

### 1. Bildungsplan laden

1. Klicke links auf **Einstellungen** und dann auf **Fächerliste holen**.
2. Klicke in das Feld **Fach**, tippe zum Beispiel „Mathematik“ und wähle dein Fach aus. In Klammern steht die Fassung, zum Beispiel V2. Gibt es mehrere, sieh auf [bildungsplaene-bw.de](https://www.bildungsplaene-bw.de) nach, welche für deine Klasse gilt. Du kannst auch mehrere laden und bei jedem Blatt wählen.
3. Klicke auf **Laden**. Das kostet nichts.

![Einstellungen mit geladenem Bildungsplan](bilder/2-einstellungen.png)

### 2. API-Schlüssel eintragen

Der API-Schlüssel ist eine Art Passwort, mit dem die App dein Guthaben nutzen darf.

1. Melde dich bei [Eden AI](https://app.edenai.run/) an und lade im Bereich für die Abrechnung (Billing) Guthaben auf.
2. Öffne die Seite [API Keys](https://app.edenai.run/settings/api-keys), lege einen Schlüssel an und kopiere ihn.
3. Füge ihn in der App unter **Einstellungen** bei **API-Schlüssel** ein.
4. Prüfe die Monatsgrenze im Feld **Höchstens US-Dollar im Monat**. Voreingestellt sind 5.
5. Klicke auf **Speichern**. Das Feld ist danach wieder leer. Der Schlüssel liegt jetzt im Schlüsselbund, dem Passwortspeicher deines Macs. Fragt macOS später, ob die App darauf zugreifen darf, stimme zu.

Bei OpenRouter findest du die Schlüssel unter [openrouter.ai/keys](https://openrouter.ai/keys). Wähle in der App dann **OpenRouter**.

### 3. Arbeitsblätter einlesen

1. Klicke auf **Sammlung** und dann auf **Ordner wählen**.
2. Trage, wenn du magst, Fach und Klasse ein. Dann tauchen die Blätter nur dort als Vorlage auf. Schreibe das Fach wie in der Fächerliste, also `Mathematik` und nicht „Mathe“. Das Kürzel `M` geht auch. Die Angaben gelten für alle Dateien im Ordner und in seinen Unterordnern.
3. Klicke auf **Einlesen** und prüfe in der Tabelle Fach und Klasse. Stimmt etwas nicht, lies die Datei mit den richtigen Angaben noch einmal ein.

![Sammlung mit eingelesenen Aufgaben](bilder/3-sammlung.png)

*Das Bild zeigt die App im Browser. Im eigenen Fenster steht oben rechts zusätzlich der Knopf **Ordner wählen**.*

**Fotos und Scans.** Gescannte PDFs werden wie andere Dateien gelesen. Fotos (JPEG, PNG, HEIC) liest die App, wenn du ein einzelnes Foto angibst oder bei einem Ordner **Auch Fotos aus dem Ordner lesen** anhakst. Der Text wird auf deinem Mac erkannt, kostenlos, und nichts wird gesendet. Die Erkennung macht Fehler, vor allem bei Formeln wie Brüchen, und Handschrift liest sie nicht zuverlässig. Solche Aufgaben sind mit „bitte prüfen“ markiert. Klicke die Aufgabe in der Tabelle an, verbessere den Text, lösche Namen und klicke auf **Text speichern**. Vorher schlägt die App sie nie von selbst als Vorlage vor.

Die App teilt jede Datei in einzelne Aufgaben. Deine Dateien bleiben, wo sie sind, und werden nicht verändert. Hast du später Dateien ergänzt oder geändert, lies den Ordner noch einmal ein. Gelöschte Dateien bleiben in der Sammlung. Du entfernst sie im Terminal mit `uebung entfernen` und dem Pfad der Datei oder des Ordners.

### 4. Suche nach Bedeutung einschalten (freiwillig)

Normalerweise vergleicht die App Wörter. „Wahrscheinlichkeit“ findet dann keine Aufgabe zum Würfeln. Die Suche nach Bedeutung findet sie.

1. Klicke unter **Einstellungen** bei **Suche nach Bedeutung** auf **Laden und einschalten**.
2. Warte, bis die Meldung „Die Suche nach Bedeutung ist an“ erscheint. Die App lädt ein Sprachmodell mit etwa 210 MB und bereitet deine Sammlung und die Bildungspläne vor. Bei einer großen Sammlung dauert das einige Minuten.

Das Modell arbeitet auf deinem Mac, kostenlos und später auch ohne Internet. Das Einlesen dauert damit etwas länger. Während du es benutzt, braucht die App etwa 700 MB Arbeitsspeicher. **Ausschalten und Sprachmodell löschen** gibt den Platz wieder frei.

### 5. KI-Modell wählen (freiwillig)

Ein Modell ist die KI, die deine Aufgaben schreibt. Eines ist schon eingestellt. Unter **Einstellungen** kannst du im Abschnitt **KI-Zugang** ein anderes wählen:

1. Klicke auf **Modell zum Erzeugen**. Die Modelle deines Dienstes erscheinen mit Preis, die günstigsten zuerst. Tippe einen Teil des Namens, um zu suchen.
2. Unter **Modell für die KI-Prüfung** kannst du ein anderes Modell für die [Prüfung](#von-der-ki-prüfen-lassen) wählen. Sonst prüft dasselbe Modell, das die Aufgaben schreibt.
3. Klicke auf **Speichern**.

![Auswahl der Modelle mit Preisen](bilder/11-modelle.png)

Der Preis gilt ungefähr für ein Arbeitsblatt mit 4 Aufgaben auf drei Niveaus oder für dessen Prüfung. Die Preise im Bild sind nur Beispiele. Wie gut ein Modell ist, sagt die App nicht. Sehr günstige Modelle können mehr Fehler machen. Probiere ein neues Modell deshalb erst mit einem Blatt aus. Die Wahl gilt je Dienst, also für Eden AI und OpenRouter getrennt.

## Ein Arbeitsblatt erstellen

### 1. Beschreiben

Klicke auf **Neues Blatt**, lass **Arbeitsblatt** gewählt und schreibe, was entstehen soll. Ein klares Thema hilft beim Suchen, zum Beispiel „Bruchrechnung, Thema Fußball“. Wähle Fach, Klasse, Zahl der Aufgaben und Niveaus. Klicke dann auf **Passendes suchen**.

![Wunsch eingeben](bilder/4-wunsch.png)

### 2. Auswahl prüfen

Die App schlägt Standards aus dem Bildungsplan und passende Aufgaben aus deiner Sammlung vor. Die besten sind schon angekreuzt. Ändere die Auswahl, wenn etwas nicht passt. Änderst du oben den Wunsch, die Klasse oder die Zahl der Aufgaben, klicke danach noch einmal auf **Passendes suchen**. Bis hierher wurde nichts an die KI gesendet.

![Vorgeschlagene Standards und Vorlagen](bilder/5-auswahl.png)

- Fährst du mit der Maus über eine Vorlage, siehst du den Anfang ihres Textes.
- Neben dem Knopf stehen die geschätzten und die höchsten Kosten für eine Anfrage.
- Unter **Was wird gesendet?** steht deine Anfrage im vollen Wortlaut. Dazu kommen nur noch feste Regeln für die KI.

Kreuzt du **Danach von der KI prüfen lassen** an, folgt eine [Prüfung](#von-der-ki-prüfen-lassen). Der Preis dafür steht daneben, und die App merkt sich deine Wahl.

Klicke auf **Arbeitsblatt erzeugen**. Das kann eine Weile dauern.

### 3. Ansehen und prüfen

Danach öffnet sich das fertige Blatt. Mit **G**, **M** und **E** wechselst du das Niveau, mit **Lösungen** siehst du die Lösungen.

![Vorschau mit dem Hinweis auf ein falsches Ergebnis](bilder/6-vorschau.png)

Steht oben in Rot „Ergebnis stimmt nicht“, hat die App beim Nachrechnen einen Fehler gefunden. Im Bild ist es Teilaufgabe b der ersten Aufgabe auf Niveau G. Auch gerundete Ergebnisse meldet sie als falsch. Textaufgaben kann sie nicht nachrechnen, und ob ein Bruch gekürzt ist, prüft sie nicht. Kein roter Hinweis heißt also nicht, dass alles stimmt.

### 4. Verbessern

Der Stift öffnet eine Aufgabe zum Bearbeiten. Der Papierkorb daneben löscht sie für alle Niveaus. Die App fragt vorher nach, rückgängig machen lässt es sich nicht.

![Eine Aufgabe bearbeiten](bilder/7-bearbeiten.png)

| Du möchtest | Du schreibst |
|---|---|
| einen Bruch | `$\frac{3}{8}$` |
| eine Hochzahl | `$x^2$` |
| ein Malzeichen | `$3 \cdot 4$` |
| ein Kästchen für das Ergebnis | `___` (drei Unterstriche) |
| Linien zum Schreiben | eine Zahl bei **Schreiblinien je Teilaufgabe** |

Im Beispiel ist die Lösung von b) falsch. Klicke bei Aufgabe 1 auf den Stift, ersetze unter **Niveau G** bei b) die Lösung durch `$\frac{1}{2}$` und klicke auf **Aufgabe speichern**. Die App erstellt dann alle PDFs neu. Das kostet nichts.

Schalte danach **Lösungen** wieder ein und sieh nach, ob alles richtig aussieht. Steht dort noch `$` oder `\frac`, fehlt ein Zeichen in der Formel. Die App meldet das nicht.

### 5. Drucken

Klicke auf **Ordner mit PDFs öffnen**. Dort liegt für jedes gewählte Niveau ein PDF, zum Beispiel `G.pdf`, und dazu als eigene Datei `Lösungen.pdf` mit den Lösungen für alle Niveaus. Öffne ein PDF mit einem Doppelklick und drucke es mit ⌘ + P.

Frühere Blätter findest du in der App links unter **Arbeitsblätter** und im Finder in deinem Benutzerordner unter `Unterricht/material/`.

## Eine Klassenarbeit erstellen

1. Klicke auf **Neues Blatt** und oben auf **Klassenarbeit**.
2. Beschreibe, was geprüft wird, und wähle Fach, Klasse, Zahl der Aufgaben und Niveaus. Gib dazu die Arbeitszeit und die erlaubten **Hilfsmittel** an, zum Beispiel „Taschenrechner“. Leer heißt: keine.
3. Klicke auf **Passendes suchen** und prüfe die Auswahl und den Preis wie beim [Arbeitsblatt](#2-auswahl-prüfen).
4. Klicke auf **Klassenarbeit erzeugen**.

![Angaben für eine Klassenarbeit](bilder/12-klassenarbeit-wunsch.png)

Wie beim Arbeitsblatt entsteht ein PDF je Niveau und eines mit allen Lösungen. Dazu kommen:

- **Auf der Arbeit:** Arbeitszeit, Hilfsmittel, die Punkte jeder Aufgabe und Teilaufgabe und Platz für Punkte und Note.
- **Bei den Lösungen:** wofür es die Punkte gibt und der Notenschlüssel, umgerechnet in Punkte.

![Fertige Klassenarbeit mit Vorschau](bilder/13-klassenarbeit.png)

Oben steht, wie viele Punkte es auf jedem Niveau gibt. Die KI soll sie gleich verteilen und die Arbeitszeit beachten. Ob das gelungen ist, prüfst du selbst, am besten rechnest du die Arbeit einmal durch.

- Mit dem Stift neben einer Aufgabe änderst du auch die Punkte und den Text, wofür es sie gibt. Punkte sind ganze Zahlen. Summen und Notenschlüssel rechnet die App neu aus.
- **Angaben ändern** öffnet Titel, Arbeitszeit, Hilfsmittel und Notenschlüssel dieser Arbeit.

### Notenschlüssel

Der Notenschlüssel besteht aus fünf Zahlen: ab so viel Prozent der Punkte gibt es die Noten 1 bis 5. Voreingestellt ist 90, 70, 50, 30, 10. Das ist nur ein Vorschlag. Trage unter **Einstellungen** bei **Notenschlüssel für neue Klassenarbeiten** den Schlüssel deiner Schule ein und klicke auf **Speichern**. Lässt du das Feld leer, entstehen Arbeiten nur mit Punkten, ohne Feld für die Note. Die App rundet die Grenzen auf halbe Punkte auf.

Derselbe Schlüssel gilt für G, M und E. Eine Note gilt also immer für das Niveau, auf dem die Arbeit geschrieben wurde.

## Folien erstellen

1. Klicke auf **Neues Blatt** und oben auf **Folien**.
2. Beschreibe die Stunde, zum Beispiel „Brüche addieren, Einstieg mit Pizza“. Wähle Fach, Klasse, Niveaus und 4 bis 15 Folien. Die Titelfolie und die Lösungsfolien kommen dazu.
3. Klicke auf **Passendes suchen** und prüfe die Auswahl und den Preis wie beim [Arbeitsblatt](#2-auswahl-prüfen).
4. Klicke auf **Folien erzeugen**.

Du bekommst einen Einstieg, Erklärungen, Beispiele, Aufgaben für die gewählten Niveaus und eine Zusammenfassung. Die Lösungen stehen immer auf einer eigenen Folie nach den Aufgaben. Ist ein Text zu lang, geht er auf einer weiteren Folie mit demselben Titel weiter.

![Fertige Folien mit Vorschau](bilder/8-folien.png)

- **PowerPoint öffnen** zeigt die Folien in dem Programm, mit dem dein Mac PowerPoint-Dateien öffnet. Dort kannst du alles ändern, auch die Formeln. Die Notizen für dich siehst du in der Referentenansicht.
- **PDF öffnen** zeigt dieselben Folien zum Vorführen, ohne Notizen.
- Mit dem Stift änderst du eine Folie in der App. PowerPoint und PDF entstehen dabei neu. Das kostet nichts.

Hast du die PowerPoint-Datei selbst geändert und speicherst danach eine Folie in der App, bleibt deine Datei erhalten. Die App legt daneben eine neue an, zum Beispiel `Folien (2).pptx`. Deine Änderungen aus PowerPoint sind in der neuen Datei nicht enthalten. Entscheide dich deshalb am besten früh für einen der beiden Wege.

Formeln schreibst du wie bei den [Arbeitsblättern](#4-verbessern). Manche Programme zeigen Formeln aus PowerPoint nicht an. Dort steht dann einfacher Text wie 1/2. Bilder kommen auf den Folien nicht vor.

Wie alles, was die KI schreibt, musst du auch die Folien vor dem Einsatz prüfen. Fertige Folien stehen links unter **Arbeitsblätter**.

## Bilder und Zeichnungen

**Bilder aus deinen Arbeitsblättern.** Beim Einlesen von PDF-, Word- oder PowerPoint-Dateien merkt sich die App die Bilder bei der Aufgabe daneben. Nach **Passendes suchen** erscheint ein Bild unter seiner Vorlage. Um es zu verwenden, hake die Vorlage an und schreibe unter **Bild beschreiben, um es zu verwenden**, was es zeigt, zum Beispiel „Rechteck, 4 cm breit und 6 cm hoch“. Gesendet wird nur deine Beschreibung, nie das Bild. Die KI schreibt dann passende Aufgaben, und die App druckt das Bild zur Aufgabe.

Du kannst ein Bild auch später einfügen oder entfernen: Stift neben der Aufgabe, dann **Verwenden** bei einem Bild aus deinen Vorlagen oder **Eigenes Bild wählen**. Das kostet nichts. Zeichnungen aus Formen in Word und gezeichnete Linien in PDFs werden nicht übernommen. Mach davon ein Bildschirmfoto und füge es als eigenes Bild ein.

**Zeichnungen mit genauen Werten.** Hake neben den Niveaus **Zeichnungen** an. Dann darf die KI Zahlenstrahlen, Koordinatensysteme mit Punkten und Geraden, Rechtecke, Dreiecke, Kreise, Bruchstreifen und Balkendiagramme ergänzen. Die App zeichnet sie selbst aus den Werten, deshalb stimmen Beschriftung und Längen. Jedes Niveau kann eigene Werte haben. Im Bearbeitungsfenster kannst du eine Zeichnung entfernen. Folien haben keine Bilder und Zeichnungen.

## Aus einem fertigen Blatt mehr machen

Öffne ein fertiges Arbeitsblatt oder eine Klassenarbeit und klicke auf **Daraus machen**. Jede Wahl ist eine Anfrage. Du siehst den Preis und was gesendet wird, und erst mit **Senden** geht etwas hinaus. Das Ergebnis ist ein neues Blatt in einem eigenen Ordner, das du wie jedes andere ändern und drucken kannst.

| Wahl | Du bekommst |
|---|---|
| **Gruppe B mit anderen Zahlen** | Dieselben Aufgaben und Punkte mit anderen Zahlen. Auf den Blättern steht „Gruppe A“ und „Gruppe B“. Für eine dritte Gruppe gehst du wieder von Gruppe A aus. |
| **Nachschreibarbeit** (beim Arbeitsblatt: **Neue Fassung mit anderen Zahlen**) | Dasselbe ohne Gruppenbuchstaben, für alle, die gefehlt haben. |
| **Übungsblatt mit Checkliste** | Ähnliche Aufgaben zum Üben und eine Liste „Ich kann …“ mit Kästchen für „sicher“ und „noch üben“. |
| **Einfache Sprache und Wortliste** | Dieselben Aufgaben in einfacher Sprache und eine Liste schwieriger Wörter. Du kannst auch nur eines davon wählen. Zahlen und Lösungen bleiben. |

Lies die Hinweise nach dem Erzeugen. Die App sagt dir zum Beispiel, wenn eine Frage noch dieselben Zahlen hat oder wenn sie den alten Wortlaut behalten hat, weil sich sonst eine Zahl geändert hätte. Hat eine Aufgabe ein Bild, prüfe, ob es zu den neuen Zahlen passt. Im Sprachunterricht kann gerade der Wortlaut geprüft werden.

Liefert die KI bei einer zweiten Gruppe oder einer einfachen Fassung nur einen Teil der Aufgaben, wird kein Blatt gespeichert. Die brauchbaren Aufgaben sind gemerkt, und der nächste Versuch fragt nur die fehlenden an.

## Als Word speichern

Öffne ein Arbeitsblatt oder eine Klassenarbeit und klicke auf **Als Word speichern**. Du bekommst je Niveau eine Word-Datei und eine mit den Lösungen, im selben Ordner wie die PDFs. Das kostet nichts. Formeln sind Word-Formeln, die du bearbeiten kannst, Zeichnungen sind Bilder. Das Aussehen ähnelt dem PDF, ist aber nicht gleich, und dein eigenes Layout wird nicht verwendet.

Änderungen in Word kommen nicht in die App zurück. Hast du eine Word-Datei geändert und speicherst erneut, bleibt deine Datei, und die neue bekommt eine Nummer, zum Beispiel `G (2).docx`.

## Eine ganze Stunde erstellen

Klicke auf **Neues Blatt** und dann auf **Ganze Stunde**. Beschreibe die Stunde und klicke auf **Passendes suchen**. Du bekommst Folien, ein Arbeitsblatt mit 4 Aufgaben und eine Hausaufgabe mit 2 Aufgaben, die zueinander passen, in drei Ordnern. Es sind drei Anfragen nacheinander. Der angezeigte Preis enthält alle, auch je eine Wiederholung für fehlende Aufgaben. Misslingt ein Schritt, bleibt das Fertige erhalten.

## Von der KI prüfen lassen

Bei der Prüfung sucht die KI Fehler in einem Arbeitsblatt, einer Klassenarbeit oder in Folien. Sie löst die Aufgaben selbst und vergleicht ihre Ergebnisse mit den Lösungen, auch bei Textaufgaben. Ein [anderes Modell](#5-ki-modell-wählen-freiwillig) als beim Erzeugen kann Fehler finden, die das erste übersieht. Eine Prüfung kostet eine weitere Anfrage. Es gibt zwei Wege:

- **Gleich nach dem Erzeugen:** Kreuze vorher **Danach von der KI prüfen lassen** an.
- **Später:** Öffne das fertige Blatt oder die Folien und klicke auf **Prüfen lassen**. Die App zeigt den Preis und was gesendet wird. Klicke auf **Prüfung starten**. Nach Änderungen kannst du **Noch einmal prüfen** wählen.

![Hinweise der Prüfung neben dem Arbeitsblatt](bilder/9-pruefung.png)

Jeder Hinweis nennt die Stelle und das Problem. Es ändert sich nichts, bis du entscheidest:

- **Übernehmen** setzt den Vorschlag ein und erstellt die Dateien neu, auch die Lösungen. Das kostet nichts.
- **Verwerfen** entfernt den Hinweis.
- Gibt es keinen Vorschlag, verbessere die Aufgabe selbst mit dem Stift und verwirf danach den Hinweis.

Änderst du einen Text, um den es in einem Hinweis geht, verschwindet der Hinweis. Auch die Prüfung übersieht Fehler, und manchmal beanstandet sie etwas Richtiges. Prüfe deshalb trotzdem alles selbst. Sie sieht nur, was in der App gespeichert ist, nicht deine Änderungen in PowerPoint.

### Festlegen, worauf die KI achtet

Unter **Einstellungen** steht im Abschnitt **KI-Prüfung** je eine Beschreibung für Arbeitsblätter, Klassenarbeiten, Lösungen und Folien. Ändere sie, wie du möchtest, zum Beispiel „Achte auf einfache Sprache für Kinder, die Deutsch lernen“. Klicke dann auf **Beschreibungen speichern**. **Mitgelieferte wiederherstellen** holt die ursprünglichen Texte zurück.

![Beschreibungen für die Prüfung in den Einstellungen](bilder/10-beschreibungen.png)

## Datenschutz und Urheberrecht

- **An die KI gehen nur:** dein Wunsch, Fach, Klasse, Niveaus, Zahl der Aufgaben oder Folien, die angekreuzten Standards und Vorlagen und feste Regeln für die KI, bei einer Klassenarbeit auch Arbeitszeit und Hilfsmittel. Fragt die App wegen fehlender Aufgaben noch einmal nach, sendet sie auch die Titel der schon fertigen Aufgaben. Bei Folien ist es genauso. Beschreibst du Bilder, gehen die Beschreibungen mit, die Bilder nicht. **Daraus machen** sendet die Aufgaben des fertigen Blatts, seine Standards und bei einer Klassenarbeit Punkte und Arbeitszeit. Bei einer ganzen Stunde gehen Folientitel und -punkte an das Arbeitsblatt weiter und dessen Aufgaben an die Hausaufgabe. Für eine Prüfung sendet sie das fertige Blatt oder die Folien mit Lösungen, die Standards, deinen Wunsch und deine Beschreibung der Prüfung. Alles geht an den Dienst, den du gewählt hast.
- **Die Suche nach Bedeutung sendet nichts.** Nur das Sprachmodell wird einmal von huggingface.co geladen.
- **Schreibe nichts über Schülerinnen und Schüler in den Wunsch.** Sieh vor dem Erzeugen unter **Was wird gesendet?** nach, ob in den Vorlagen Namen stehen. Die App entfernt sie nicht.
- **Urheberrecht:** Die App prüft nicht, ob du eine Vorlage an eine KI senden darfst. Das entscheidest du, zum Beispiel bei Seiten aus einem Schulbuch. Kreuze nur an, was du senden darfst.
- **Eden AI:** Die App nutzt die EU-Adresse von Eden AI und bietet nur Modelle an, die es laut Eden AI in der EU gibt. **OpenRouter:** Die App verlangt Anbieter, die Eingaben laut OpenRouter nicht für eigene Zwecke speichern. Das kann auch außerhalb der EU sein.
- Kläre mit deiner Schule, ob du einen solchen Dienst dienstlich nutzen darfst.

## Kosten

Bildungsplan, Einlesen, Suchen, Bearbeiten und PDFs kosten nichts. Nur **Arbeitsblatt erzeugen**, **Klassenarbeit erzeugen**, **Folien erzeugen** und jede Wahl unter **Daraus machen** kosten Geld, je eine Anfrage. Eine ganze Stunde sind drei Anfragen, und eine [Prüfung](#von-der-ki-prüfen-lassen) kostet eine weitere. Den geschätzten Preis siehst du vorher neben dem Knopf. Der Preis im Bild oben ist nur ein Beispiel. Fehlen in der Antwort Aufgaben oder Folien, fragt die App höchstens einmal nach. Das kostet zusätzlich, im ungünstigsten Fall noch einmal so viel.

Könnte eine Anfrage die Monatsgrenze überschreiten, wird sie nicht gesendet. Den Verbrauch siehst du unter **Einstellungen**. Schickst du genau dieselbe Anfrage noch einmal, bekommst du kostenlos eine Kopie des ersten Blatts ohne deine Änderungen. Hatten beim ersten Mal Aufgaben gefehlt, wird neu gesendet. Für neue Aufgaben ändere den Wunsch ein wenig.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| `command not found: uv` | Schließe das Terminal und öffne es neu. Hilft das nicht, wiederhole Schritt 1 der Installation. |
| `command not found: uebung` | Gib `uv tool update-shell` ein. Schließe dann das Terminal und öffne es neu. |
| „Es ist kein Schlüssel hinterlegt“ | Trage den Schlüssel unter **Einstellungen** ein und klicke auf **Speichern**. |
| „Diese Anfrage könnte bis zu … kosten“ | Deine Monatsgrenze reicht nicht. Erhöhe sie unter **Einstellungen** oder warte bis zum nächsten Monat. |
| Der Ordner „gibt es nicht“. | Schreibe `Documents` statt „Dokumente“, zum Beispiel `~/Documents/Mathe`. |
| Das Fenster geht nicht auf oder bleibt leer. | `uebung start --browser` öffnet die App im Browser. Den Knopf **Ordner wählen** gibt es dort nicht. Tippe den Ordner ein, zum Beispiel `~/Documents/Mathe`. |
| „Kein lesbarer Text gefunden“ | Die App erkennt in der Datei keinen Text. Versuche ein schärferes, gerade aufgenommenes Foto. |
| Eine Datei fehlt, und es kommt keine Meldung. | Aus einem Ordner liest die App PDF, Word, PowerPoint und Text, Fotos nur mit **Auch Fotos aus dem Ordner lesen**. Andere Dateien wie Pages übergeht sie. Speichere sie als PDF. |
| Eine alte `.ppt`-Datei wird nicht gelesen. | Installiere [LibreOffice](https://www.libreoffice.org) oder speichere die Datei als `.pptx`. |
| Meine Aufgabe erscheint nicht als Vorlage. | Prüfe unter **Sammlung** Fach und Klasse. Beim Fach muss `Mathematik` oder `M` stehen, nicht „Mathe“. Nenne im Wunsch ein Wort, das in der Aufgabe vorkommt, oder schalte die [Suche nach Bedeutung](#4-suche-nach-bedeutung-einschalten-freiwillig) ein. |
| „Das Sprachmodell lässt sich nicht laden“ | Prüfe die Internetverbindung und klicke noch einmal auf **Laden und einschalten**. Ein Schulnetz kann huggingface.co sperren. Versuche es dann zu Hause. |
| „hat den Schlüssel nicht angenommen“ | Kopiere den Schlüssel noch einmal. Prüfe, ob in der App der richtige Dienst gewählt ist. |
| „Die KI-Prüfung ist nicht gelungen“ | Dein Blatt ist gespeichert. Der Grund steht dahinter. Öffne das Blatt und klicke auf **Prüfen lassen**, um es noch einmal zu versuchen. |
| Ein Modell ist „nicht verfügbar“ oder „gibt es nicht mehr“. | Der Dienst bietet es nicht mehr an. Wähle unter **Einstellungen** ein [anderes](#5-ki-modell-wählen-freiwillig) und klicke auf **Speichern**. |
| Bei den Modellen stehen keine Preise. | Die App konnte die Liste nicht laden. Der Grund steht darunter. Prüfe die Internetverbindung und öffne die **Einstellungen** noch einmal. |
| Mein Fach fehlt in der Liste. | Manche Fassungen gibt es nur als PDF. Sie lassen sich noch nicht laden. |

## Für Fortgeschrittene

Fast alles geht auch ohne Fenster im Terminal. Nur Aufgaben änderst du dort von Hand in der Datei `blatt.json` und führst danach `uebung pdf ORDNER` aus. `uebung --help` zeigt alle Befehle und `uebung neu --help` die Angaben zu einem Befehl.

```sh
uebung schluessel eden                      # API-Schlüssel eingeben
uebung plan faecher                         # Kürzel und Fassungen aller Fächer
uebung plan laden M --fassung V2            # Bildungsplan Mathematik laden
uebung einlesen ~/Documents/Mathe --fach M --klasse 6
uebung neu "Bruchrechnung, Thema Fußball" --fach M --klasse 6
uebung klassenarbeit "Bruchrechnung" --fach M --klasse 6 --zeit 45 --hilfsmittel "Taschenrechner"
uebung folien "Brüche addieren" --fach M --klasse 6 --anzahl 8
uebung stunde "Brüche addieren" --fach M --klasse 6
```

| Befehl | Zweck |
|---|---|
| `uebung neu … --vorschau` | zeigt die Anfrage, sendet nichts |
| `uebung neu … --frisch` | erzeugt auch bei gleicher Anfrage ein neues Blatt |
| `uebung neu … --standard "3.1.1 (16)" --aufgabe 12` | bestimmt Standard und Vorlage selbst |
| `uebung klassenarbeit … --vorschau` | zeigt die Anfrage für eine Klassenarbeit. Alle Angaben von `uebung neu` gehen hier auch. |
| `uebung folien … --vorschau` | zeigt die Anfrage für Folien. `--frisch`, `--standard` und `--aufgabe` gehen hier auch. |
| `uebung neu … --pruefen` | lässt das Ergebnis danach von der KI prüfen. Geht auch bei `uebung klassenarbeit`, `uebung folien` und `uebung los`. |
| `uebung pruefen ORDNER` | lässt ein fertiges Blatt, eine Klassenarbeit oder Folien prüfen. `--vorschau` zeigt nur die Anfrage. |
| `uebung neu … --zeichnungen` | erlaubt der KI Zeichnungen, auch bei `klassenarbeit` und `stunde` |
| `uebung neu … --aufgabe 12 --bild "12=Rechteck, 4 cm mal 6 cm"` | verwendet das Bild der Aufgabe 12 aus der Sammlung |
| `uebung bild ORDNER 2 foto.png` | setzt ein Bild bei Aufgabe 2 eines fertigen Blatts, ohne Datei wird es entfernt |
| `uebung variante ORDNER` | Gruppe B, mit `--nachschrieb` eine Nachschreibarbeit |
| `uebung ueben ORDNER` | Übungsblatt mit Checkliste |
| `uebung sprache ORDNER` | einfache Sprache und Wortliste, mit `--nicht-einfach` oder `--keine-woerter` nur eines |
| `uebung word ORDNER` | speichert Word-Dateien |
| `uebung einlesen ORDNER --fotos` | liest auch Fotos |
| `uebung text 12` | zeigt den Text der Aufgabe 12, `--aendern` öffnet einen Editor |
| `uebung sammlung brüche` | sucht Aufgaben und zeigt ihre Nummern |
| `uebung entfernen ORDNER` | nimmt Dateien aus der Sammlung, löscht sie aber nicht |
| `uebung plan suchen "Flächeninhalt" --fach M` | sucht Standards |
| `uebung pdf ORDNER` | erstellt die PDFs eines Blatts oder die Dateien der Folien neu |
| `uebung einstellen --sprache en` | zeigt Meldungen auf Englisch |
| `uebung einstellen --suche lokal` | schaltet die Suche nach Bedeutung ein, `--suche wort` wieder aus |
| `uebung einstellen --pruefen` | lässt neue Arbeitsblätter, Klassenarbeiten und Folien immer prüfen, `--nicht-pruefen` schaltet das aus |
| `uebung einstellen --notenschluessel "90, 70, 50, 30, 10"` | setzt den Notenschlüssel für neue Klassenarbeiten, `""` heißt ohne Noten |
| `uebung modelle` | zeigt KI-Modelle mit Preis |
| `uebung einstellen --modell NAME` | wählt ein anderes Modell |
| `uebung einstellen --pruefmodell NAME` | wählt ein eigenes Modell für die KI-Prüfung, `--pruefmodell ""` nimmt wieder dasselbe |
| `uebung einstellen --ordner ORDNER` | legt Arbeitsblätter, Bildungspläne und Layouts woanders ab als in `~/Unterricht`. Vorhandenes musst du selbst verschieben. |

### Ordner mit uebung.toml

Eine Datei `uebung.toml` im Ordner merkt sich Fach und Klasse und kann gleich mehrere Blätter bestellen.

```sh
uebung vorbereiten ~/Documents/Mathe        # legt die Datei an
open -e ~/Documents/Mathe/uebung.toml       # öffnet sie zum Ausfüllen
uebung los ~/Documents/Mathe                # liest den Ordner ein und erzeugt alle Blätter
```

Ausgefüllt sieht sie zum Beispiel so aus:

```toml
fach = "M"
klasse = "6"

[[blatt]]
wunsch = "Bruchrechnung, Thema Fußball"

[[blatt]]
wunsch = "Flächeninhalt von Rechtecken"
niveau = "GM"
anzahl = 3
```

Die Angaben gelten auch für Unterordner. Ein Unterordner kann eine eigene Datei haben, zum Beispiel mit einer anderen Klasse. Vor jedem Blatt fragt `uebung los`, ob es die Anfrage senden soll.

### Eigenes Layout

```sh
uebung layout neu schule                    # legt ~/Unterricht/layouts/schule an
uebung pdf ORDNER --layout schule           # probiert es an einem fertigen Blatt aus
uebung einstellen --layout schule           # gilt ab jetzt immer
```

Schrift, Farben, Kopfzeile und Aufteilung stehen in `layout.typ`, geschrieben in der Satzsprache [Typst](https://typst.app/docs). Ein Schullogo legst du in denselben Ordner und fügst es mit `#image("logo.png", width: 2cm)` ein. Im Fenster wählst du das Layout unter **Einstellungen**. Ein neues Layout erscheint dort nach einem Neustart der App. Fertige PDFs ändern sich erst mit `uebung pdf ORDNER`. Blätter mit Punkten, Bildern, Zeichnungen, Gruppe, Checkliste oder Wortliste benutzen dein Layout nur, wenn es diese zeigt, wie das mitgelieferte (ein jetzt neu angelegtes tut das). Sonst nimmt die App dafür das mitgelieferte, damit nichts fehlt. Für Folien gilt das Layout nicht. Ihr Aussehen änderst du in PowerPoint.
