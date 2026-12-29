# Developer guide

How the app in `backend/` is built and why. For using the app, see the [user guide](user-guide.md) ([German](handbuch.md)). Keep both languages in step when you change one.

Code and comments are in German, because the users and the curriculum are. The app shows its texts in German or English. The [glossary](#glossary) translates the names you meet most.

## Contents

[Quick start](#quick-start) · [Ideas behind the design](#ideas-behind-the-design) · [Architecture](#architecture) · [From request to PDF](#from-request-to-pdf) · [Data on disk](#data-on-disk) · [Security and privacy rules](#security-and-privacy-rules) · [Common changes](#common-changes) · [Testing](#testing) · [Known limits](#known-limits) · [Glossary](#glossary)

## Quick start

You need [uv](https://docs.astral.sh/uv/) and Git. Python 3.11 or newer is installed by uv if missing.

```sh
git clone https://github.com/majuwa/exercise-management
cd exercise-management/backend
uv sync
uv run pytest
uv run ruff check
uv run python tests/demo.py     # the interface with sample material and a simulated AI, free
uv run uebung start             # the real app with your own settings
```

The demo needs no key and keeps everything in a temporary folder. Open the address with `?k=demo`; the other one it prints has no key and is refused. To get a worksheet:

1. **Einstellungen:** click **Fächerliste holen**, choose *Mathematik (V2)* and click **Laden**. This uses the real website.
2. **Sammlung:** enter `~/Documents/Mathe` and click **Einlesen**.
3. **Neues Blatt:** describe a worksheet, for example `Bruchrechnung`. The demo always returns the same tasks.

On Linux, start the real app with `uv run uebung start --browser`, unless GTK or Qt with Python bindings is installed. It needs a loaded curriculum and an API key.

## Ideas behind the design

1. **One paid call per worksheet or slide deck.** Everything that can be done locally is: reading files, text recognition, search, checking results, typesetting, drawing, Word export. All levels come from one request. A second call happens only for missing tasks, and only once. The optional AI review is one more call. A whole lesson is the one exception with three.
2. **Show before sending.** The teacher first sees the text of the request and its price. The prepared request is an object (`Vorhaben`). Its text is sent unchanged, together with the fixed rules and the JSON schema. A follow-up for missing tasks is sent without asking and is not part of the price shown, but the monthly limit is checked again.
3. **The model returns data, not a document.** It fills a JSON schema with tasks and solutions. Our layout turns it into a PDF. That keeps answers short, lets teachers edit single tasks and lets schools change the look.
4. **Do not trust the answer.** Each task is validated, simple arithmetic is recalculated with exact fractions, and unknown formulas are shown as text instead of being guessed. A wrong result is reported in the interface and on the solution sheet, but does not block anything. The teacher decides. The same holds for the findings of the AI review.

The reasons for the chosen tools and the rejected alternatives are in two design documents: [Typst, NiceGUI, reading files](../openspec/changes/add-python-backend/design.md) and [search by meaning](../openspec/changes/add-local-semantic-search/design.md).

## Architecture

A simple layered architecture. Arrows point to what a layer uses.

```mermaid
flowchart TD
  subgraph I[Interfaces]
    gui[gui.py]
    cli[cli.py]
  end
  subgraph S[Services]
    dienst[dienst.py]
    erzeugen[erzeugen.py]
  end
  subgraph F[Functions]
    sammlung[sammlung.py]
    einlesen[einlesen.py]
    suche[suche.py]
    bedeutung[bedeutung.py]
    bildungsplan[bildungsplan.py]
    ki[ki.py]
    pruefung[pruefung.py]
    satz[satz.py]
    praesentation[praesentation.py]
    folien[folien.py]
    einstellungen[einstellungen.py]
    auftrag[auftrag.py]
    formeln[formeln.py]
    rechnen[rechnen.py]
    arbeit[arbeit.py]
  end
  M[modelle.py]
  I --> S --> F --> M
```

`texte.py` is left out. Modules in one layer may use each other: `dienst.py` uses `erzeugen.py`, `sammlung.py` uses `einlesen.py`, `satz.py` and `praesentation.py` use `folien.py`, and `pruefung.py` uses `ki.py`.

Layers are open: an interface may call a function module directly for a single step, such as listing layouts. If an action needs several steps, it belongs in `dienst.py`, so that both interfaces do the same thing.

Two rules are tested in `tests/test_aufbau.py`: nothing below the interfaces imports them, and the only link between them is that `uebung start` opens the window.

| Module | Responsibility |
|---|---|
| `cli.py` | Commands, options and printed output (Typer) |
| `gui.py` | The window (NiceGUI in a pywebview window) |
| `dienst.py` | Steps that belong together: create a sheet, save an edit, load a curriculum |
| `erzeugen.py` | Pick templates and standards, prepare and send the request, store the result |
| `ki.py` | Prompt, JSON schema, cost estimate, Eden AI and OpenRouter |
| `pruefung.py` | AI review: request, reading, accepting and dismissing findings |
| `sammlung.py` | The collection of tasks in SQLite |
| `einlesen.py` | Text and pictures from PDF, DOCX, DOC, PPTX, PPT, MD, TXT and photos, split into tasks |
| `bilder.py`, `ocr.py` | Pictures of tasks, and text recognition |
| `ableiten.py` | Second group, retake, practice sheet, simple language |
| `stunde.py` | Slides, worksheet and homework in one step |
| `word.py` | Worksheet or exam as Word files |
| `suche.py` | Word search (BM25 over word stems and parts of compounds), and combining it with the search by meaning |
| `bedeutung.py` | Search by meaning: download the language model, compute and store vectors |
| `bildungsplan.py` | Load the curriculum from the ministry's website, choose standards |
| `auftrag.py` | `uebung.toml`: details for a folder and a list of worksheets |
| `satz.py`, `layouts/` | Worksheet or slide deck to PDF or PNG with Typst |
| `folien.py` | Spread a slide deck over pages, with solution slides and continuation slides |
| `praesentation.py` | Slide deck to an editable PowerPoint file |
| `formeln.py` | Word and PowerPoint formulas to LaTeX, LaTeX to Typst, PowerPoint and plain text |
| `arbeit.py` | Exams: add up points, read the grading key and convert it to points |
| `rechnen.py` | Recalculate simple terms |
| `einstellungen.py` | Settings, keys, cost log |
| `modelle.py` | Shared data formats |
| `texte.py`, `sprachen/` | Translation and shared wording |

This is not a strict onion architecture. `erzeugen.py` uses the database, files and the AI provider directly, without interfaces in between. With one implementation of each, interfaces would only add code. If a second collection or a provider with a different API arrives, that is the moment to add one there.

## From request to PDF

```mermaid
sequenceDiagram
  participant UI as gui.py / cli.py
  participant E as erzeugen.py
  participant D as dienst.py
  participant KI as ki.py
  UI->>E: vorschlaege (window only)
  E-->>UI: standards and tasks to tick
  UI->>E: plane
  E->>KI: modelle (list with prices)
  E-->>UI: Vorhaben: request, templates, price
  UI->>D: erstelle(Vorhaben)
  D->>E: erzeuge
  E->>KI: frage (skipped if cached)
  E-->>D: checked worksheet
  D->>D: store blatt.json, typeset PDFs
  D-->>UI: result and folder
```

- **Choosing.** `rangfolge` ranks tasks and standards against the request by their words. If the search by meaning is on, `verbinde` combines this with the similarity from `Bedeutung.naehe`. Automatically, at most three tasks (4,000 characters together) and three standards are used. In the window the teacher can tick others.
- **Local retrieval.** This is the idea of RAG: only the best matches go to the paid model. The search by meaning uses EmbeddingGemma 2 (text part, 4 bit) in ONNX Runtime inside the app. It is off by default. Without the model, the word search works alone, but does not find synonyms.
- **Price.** `schaetze` returns an expected and a highest price. The highest price must fit into what is left of the monthly limit. Otherwise nothing is sent.
- **Models.** The settings window loads the provider's list when it is opened. `dienst.modellpreise` estimates a typical worksheet and its review for each model, so that prices can be compared. The [design](../openspec/changes/add-model-picker/design.md) has the reasons.
- **Checking.** `lies_antwort` validates each task alone, so one broken task does not lose the others. Broken tasks are dropped and requested once more. The raw answer is not stored; to debug a bad one, log `a.text` in `erzeuge`.
- **Typesetting.** A layout is a folder with `layout.typ`. It is copied to a temporary folder together with `daten.json`, and Typst may read only that folder.

### Exams

An exam (Klassenarbeit) is a `Blatt` with the field `arbeit`: working time, permitted aids and grading key. Each `Item` then has points `p` and a note `b` on what they are for. Everything else is shared with worksheets. The [design](../openspec/changes/add-exams/design.md) has the reasons.

- **Request.** `KLASSENARBEIT` in `ki.py` has its own rules and schema. `lies_arbeit` drops tasks without points, so they are requested once more.
- **Totals and grades** are never asked from the model. `arbeit.py` computes them each time the PDFs are made. The grading key is not part of the request, so `erzeuge` puts the current one into a cached exam.
- **Custom layouts.** A layout that does not mention `daten.arbeit` would silently leave out the points. `kann_arbeiten` in `satz.py` detects this and the built-in layout is used.

### Slides

Slides take the same path. `Art` in `ki.py` bundles what differs: rules, schema, expected length and how the answer is read. `BLATT`, `KLASSENARBEIT` and `FOLIEN` are its values for creating, and `Vorhaben` carries the chosen one.

- **Same pages for both files.** `seiten` in `folien.py` turns a `Foliensatz` into pages. It adds the title and solution slides without the model and splits long content by an estimated height. `praesentation.py` and `layouts/folien/layout.typ` only draw these pages. All measurements are in `folien.py`, so change them there.
- **Formulas.** `formeln.py` parses LaTeX once and writes Typst, PowerPoint's OMML or plain text from the result. All three therefore know the same commands.
- **Fallback.** A text box with formulas is stored twice in the PowerPoint file, once with formulas and once with plain text, in `mc:AlternateContent`. `python-pptx` skips such boxes, so `einlesen.py` unwraps them before reading.
- **Changed files.** `folien.json` holds the checksum of the last PowerPoint file the app wrote. If the file on disk differs, `speichere_folien` writes a new one next to it.

### Pictures, drawings and scans

The [design](../openspec/changes/add-pictures-and-diagrams/design.md) and the [design for scans](../openspec/changes/add-scan-reading/design.md) have the reasons.

- **Pictures.** `einlesen.lies` stores each picture in the data folder (`bilder.py`) and leaves a marker `[Bild:<hash>]` in the task text. Requests and searches never contain the hash. A finished sheet copies its pictures into its own `bilder/` folder.
- **Drawings** are data (`Figur`: kind, numbers, labels), validated in `modelle.py` and drawn only by `layouts/standard/zeichnen.typ`. Word export renders the same file to PNG. `mit_zusaetzen` in `ki.py` adds rules and schema only when drawings or pictures are on, so other requests cost the same as before.
- **Recognised text.** `ocr.py` uses Apple Vision on macOS and Tesseract elsewhere. Tasks from it have `ungeprueft` set and are never chosen automatically, because scans can hold pupils' names. A text the teacher saved is not overwritten while the file is unchanged.
- **Reader version.** Raise `LESER` in `einlesen.py` when reading finds more than before. Unchanged files are then read once again.

### Sheets made from sheets, and lessons

- `ableiten.py` makes a second group, a retake, a practice sheet or a simpler version from a finished `Blatt`. Answers name each task by `nr`. What must not change (points, lines, pictures, and for simpler language the solutions) is copied from the original, not trusted from the answer. Usable tasks of an incomplete answer are kept in `speicher/*.teil.json`.
- `stunde.py` chains slides, worksheet and homework. The shown maximum includes one repeat per step and is checked against the monthly limit before the first request.
- `word.py` writes Word files from the same data as the layout (`satz.daten`). `word.json` holds checksums, so that a file the teacher changed is not overwritten.

### AI review

`dienst.pruefe` sends a finished `Blatt` or `Foliensatz` once more, with its own `Art`. The [design](../openspec/changes/add-ai-review/design.md) has the reasons.

- **Request.** `REGELN` in `pruefung.py` fixes the form of the answer. The descriptions from the settings follow it. An empty setting means the built-in description. All tasks come first and the solutions last, and the answer starts with the field `rechnung`, so that the model solves before it compares. The app does not keep that field.
- **Findings.** `lies_befunde` checks each `Befund`. An unknown place makes it a general remark, and a suggestion that `nachrechnen` refutes is dropped. `None` means the answer was unreadable, which must never look like "no findings".
- **Outdated findings.** `alt` holds the text a finding refers to. `offene` hides findings whose text has changed. Delete tasks and slides only through `ohne_teil`, which moves the numbers of the other findings.
- **Model.** An empty `pruefmodell_<provider>` means the model for creating. If the chosen review model no longer exists, `Vorhaben.pruefmodell` is `None` and the worksheet can still be created.
- **Order.** In `erstelle`, all files are written before the review. If the review fails, `pruef_fehler` says why and nothing is lost.

## Data on disk

| Where | What |
|---|---|
| `~/Unterricht/material/<title>/`, for exams `Klassenarbeit <title>/` | `blatt.json` (the source, with the findings of the review) and the PDFs made from it |
| the same folder, for slides | `folien.json` (the source), `Folien.pptx` and `Folien.pdf` |
| `~/Unterricht/bildungsplan/importiert/` | Loaded curricula as JSON |
| `~/Unterricht/layouts/<name>/` | Custom layouts |
| Data folder: `einstellungen.json` | Settings |
| Data folder: `sammlung.sqlite` | Text of the tasks with path, checksum, subject and class |
| Data folder: `modelle/` | The language model for the search by meaning, about 210 MB |
| Data folder: `vektoren.sqlite` | One vector for each task and standard, by hash of the text. A cache: it can be deleted and is filled again. |
| Data folder: `speicher/` | Finished worksheets and slide decks by hash of provider, model and request text. Incomplete ones are not stored. Also the findings of reviews. |
| Data folder: `kosten.jsonl` | One line per paid call |
| Keychain, service `uebungsblatt` | API keys |

The data folder is `~/Library/Application Support/uebungsblatt-cli` on a Mac and `~/.config/uebungsblatt-cli` on Linux. `~/Unterricht` is the default of the setting `ordner` and does not move with the data folder. These environment variables override the defaults:

| Variable | Effect |
|---|---|
| `UEBUNGSBLATT_DATEN` | Another data folder |
| `UEBUNGSBLATT_EDEN_KEY`, `UEBUNGSBLATT_OPENROUTER_KEY` | Key without the keychain |

## Security and privacy rules

Keep these when you change something:

- Only tasks chosen as templates are sent, and the interface shows them first. The app does not judge copyright; the teacher does.
- Text from files or the model reaches Typst only as data in `daten.json`. Formulas pass through `latex_nach_typst`, which rejects everything it does not know, because its result is evaluated.
- The window is a local web page. It listens on `127.0.0.1` only, refuses other host names and opens only with a random key created at each start.
- The search by meaning sends no text. The only request goes to `huggingface.co` to download the model from a fixed revision, and each file is checked with SHA-256.
- Eden AI is called at its EU address, and only models with an EU region are offered. OpenRouter requests carry `data_collection: deny`.
- Expected problems raise `Fehler` with one sentence for the teacher. Anything else is a bug and may crash.

## Common changes

**Read another file format.** Add the extension to `FORMATE` and a branch in `lies` in `einlesen.py`. Return plain text with formulas as `$LaTeX$`. Put each paragraph on its own line, because tasks are recognised by how a line starts (`Aufgabe 1`, `1.`). Add a test in `test_einlesen.py`, and update the format lists in `cli.py`, `gui.py` and the manual. Unchanged files are skipped, so raise `LESER` after changing a reader.

**Add an AI provider.** `Zugang` expects `GET /models` with a `data` list and an API compatible with OpenAI's chat completions, including JSON schema output.

1. Extend `Anbieter` in `modelle.py` and add name and address to `ANBIETER` in `ki.py`.
2. Write a function like `_aus_eden` that turns an entry of the model list into a `Modell`, and select it in `Zugang._lade_modelle`. Otherwise the list is read as OpenRouter's and comes back empty without an error.
3. Add the provider's options for data protection and reasoning in `Zugang.frage`. By default no data protection option is sent.
4. Add the fields `modell_<name>` and `pruefmodell_<name>` in `einstellungen.py` and extend `Einstellungen.modell` and `Einstellungen.pruefmodell`.
5. Add a test like `test_openrouter_ohne_datensammler`.

The settings window, `uebung einstellen` and `UEBUNGSBLATT_<NAME>_KEY` then work without further changes.

**Change the language model.** Edit `MODELL` in `bedeutung.py`: name, revision, sizes, checksums and the texts placed before requests and tasks. The model must accept `input_ids` and `attention_mask` and return `sentence_embedding`. A new name makes the app compute all vectors again. `unten` and `oben` depend on the model, because each one spreads its similarities differently. Set them so that wrong matches fall below `unten`, and compare with `uv run python tests/suchqualitaet.py`.

**Change what is compared.** `suchtext` in `sammlung.py` and `_suchtext` in `bildungsplan.py` are the texts for both searches. Changed texts get new vectors on the next search.

**Change the prompt.** Edit `REGELN` or `schreibe_anfrage` in `ki.py`. Both are part of the price. Old answers stay valid in the cache when only `REGELN` changes, because the hash covers the request but not the rules. Delete `speicher/` to test a new version.

**Add a field to a worksheet.** Extend `modelle.py` with a default so that old `blatt.json` files still load. If the model should fill it, add it to `schema` and `REGELN`. Pass it on in `daten` in `satz.py` and use it in `layout.typ`. Custom layouts are copies and need the change too. The cache does not notice changes to `schema` or `REGELN`, so test with `uebung neu … --frisch` or delete `speicher/`.

**Change the review.** Edit `REGELN` or the `BESCHREIBUNG_…` texts in `pruefung.py`. Both are part of the hash, so old reviews are not reused. A field the reviewer may correct needs an entry in `Feld`, in `FELDER_BLATT` or `FELDER_FOLIEN`, and in `_stelle` and `ort`.

**Change the slides.** The request is in `REGELN_FOLIEN` and `schema_folien` in `ki.py`. A new kind of slide needs an entry in `FolienArt`, in the schema and in the rules, and in `seiten` if it is drawn differently. Any change to the look has to be made in both `praesentation.py` and `layouts/folien/layout.typ`.

**Add or change a text on screen.** Wrap it in `txt("…")` from `texte.py`, with values as named arguments: `txt("{zahl} Dateien", zahl=n)`. The German text is the key, so add the same key with the English text to `sprachen/en.json`. A test fails if a translation is missing, unused or has other placeholders. Worksheets, the request to the model, the commands and their `--help` stay German.

**Add a language.** Add it to `SPRACHEN` in `texte.py`, to `sprache` in `einstellungen.py` and `cli.py` and to the page language in `gui.py`, and copy `en.json`. Extend `test_sprache.py` to check the new file.

**Add an action to both interfaces.** Put it in `dienst.py` and call it from `gui.py` and `cli.py`. In the window, run slow work through `run.io_bound`, or the window freezes. Start it with `self.arbeite`, which shows progress and turns `Fehler` into a message. In `cli.py`, `@meldet` below `@app.command()` does the latter.

New features and changed behaviour are planned with OpenSpec first, fixes are not. See the [README](../README.md).

## Testing

| File | Covers |
|---|---|
| `test_einlesen.py` | Reading files, formulas |
| `test_kern.py` | Search, curriculum, recalculation, requests, layouts |
| `test_ablauf.py` | Whole path through the command line |
| `test_gui.py` | Whole path through the window by simulated clicks |
| `test_bedeutung.py` | Search by meaning with a simulated language model |
| `test_folien.py` | Slides: pages, PowerPoint file, PDF, command line |
| `test_arbeit.py` | Exams: points, grading key, layouts, command line and window |
| `test_pruefung.py` | AI review: findings, settings, command line and window |
| `test_modellwahl.py` | Choosing models: list, prices, separate review model, missing models |
| `test_abbildungen.py`, `test_scan.py` | Pictures, drawings, scans and photos |
| `test_ableiten.py`, `test_stunde.py`, `test_word.py` | Sheets made from sheets, lessons, Word |
| `test_gui_neues.py` | These through the window |
| `test_sprache.py` | Complete translations, switching the language |
| `test_aufbau.py` | Direction of imports, nothing is paid for a missing layout |
| `fenster.py` | Opens the real window. Run by hand or by CI on macOS |
| `suchqualitaet.py`, `suchproben.py` | Measures both searches with the real language model. Run by hand, needs the internet |
| `demo.py`, `bilder.py` | Demo and the screenshots of the manual |

Tests never use the network or a real key. `FalscherAnbieter` in `conftest.py` plays the AI and records what was sent. Sample files are in `tests/fixtures/`.

CI (`.github/workflows/pruefen.yml`) runs lint and tests on Linux and macOS and opens the real window on macOS.

To renew the screenshots after a change to the window:

```sh
uv run --with playwright playwright install chromium       # once
uv run python tests/demo.py                                # first terminal
uv run --with playwright python tests/bilder.py            # second terminal, German
```

Restart the demo and add `en` to the last command for the English pictures.

## Known limits

- No call with a real key has been made, so quality and true cost are unknown. Tests use a simulated provider. For a first call, set a low limit at the provider and with `uebung einstellen --limit 1`, look at the request with `uebung neu … --vorschau`, then compare the cost shown with the provider's own figures.
- How many mistakes the AI review finds, and how often it is wrong, has not been measured. Neither has the benefit of a different model for the review.
- Reading and search have been tested with small sample files, not with a teacher's real collection.
- The search by meaning was measured with tasks and requests written for this purpose, on Linux. In that test the best task was right in 78 % of requests, with words alone in 28 %. Speed and memory on a Mac have not been measured.
- The PowerPoint file has been opened with LibreOffice only, not with PowerPoint or Keynote. LibreOffice shows the plain text instead of the formulas.
- The app does not check whether an exam fits its working time or has the same number of points at each level. It shows the totals.
- Text recognition of scans is weak for formulas, and has been tested with printed sample text only. On the Mac it runs in CI, not on a real teacher's scans. Vector drawings in PDFs and shapes in Word are not taken over. Slides contain no pictures or drawings.
- How good the drawings, second groups and simpler versions are that a real model returns has not been tried. Word files have been checked with LibreOffice and python-docx, not with Word or Pages.
- Curriculum versions that exist only as PDF cannot be loaded. The import depends on the structure of the ministry's website.
- There is no Mac app bundle and no Canva import.

## Glossary

| German | English |
|---|---|
| Arbeitsblatt, Blatt | worksheet |
| Aufgabe, Teilaufgabe (`Item`) | task, part of a task |
| Auftrag (`auftrag.py`) | order: what a folder's `uebung.toml` asks for |
| `auftrag` in a task | instruction for the pupils |
| Bildungsplan, Fassung | curriculum, version (V1, V2, V3.0) |
| Bezug | reference to a standard, such as 3.1.1 (16) |
| Bedeutung | meaning; the search by meaning |
| Befund | finding of the AI review |
| Bereich | area of the curriculum; in `bedeutung.py` the group a vector belongs to |
| Dienst | service |
| `ein` | alias for the module `einstellungen`; in `ki.py` input tokens, with `aus` for output tokens |
| einlesen | read in, import |
| erzeugen | generate |
| `f`, `l` in `Item` | question (Frage), solution (Lösung) |
| Folie, Foliensatz | slide, slide deck |
| Fehler | expected error with a message for the user |
| `grenze` | limit of output tokens |
| `naehe` | similarity of meaning, 0 to 1 |
| Klassenarbeit, `arbeit`, `Arbeit` | exam (written class test) and its details |
| Notenschlüssel, `schluessel`, `grenzen` | grading key: in percent, and converted to points |
| `p`, `b` in `Item` | points (Punkte), what they are for (Bewertung) |
| Lücke, Zeilen | gap to fill in (`___`), writing lines |
| Niveau G, M, E | level: basic, middle, advanced |
| `plane`, `schaetze`, `frage`, `setze` | plan, estimate the price, ask the model, typeset |
| Prüfung, `pruefen` | AI review, to review |
| Sammlung | collection |
| Satz, setzen | typesetting, to typeset |
| Schlüssel | API key |
| Treffer | search hit |
| Vorhaben | prepared request with its price |
| Vorlage | template: an existing task shown to the model as an example |
| Vorspann | text before the first task |
| Wunsch | what the teacher asks for |
| Zugang | connection to a provider |
| Zusatz | extra text for one level |
