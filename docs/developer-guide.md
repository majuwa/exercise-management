# Developer guide

How the Python version in `backend/` is built and why. For using the app, see the [Handbuch](handbuch.md) (German).

Code, comments and user messages are in German, because the users and the curriculum are. The [glossary](#glossary) translates the names you meet most. The Electron app in `src/` is paused and not covered here.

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

The demo needs no key and keeps everything in a temporary folder. Open the address it prints. Loading a curriculum in it does use the real website.

## Ideas behind the design

1. **One paid call per worksheet.** Everything that can be done locally is: reading files, search, checking results, typesetting. All levels come from one request. A second call happens only for missing tasks, and only once.
2. **Show before sending.** The teacher sees the exact request and its price first. The prepared request is an object (`Vorhaben`), and that object is what gets sent.
3. **Publisher material never leaves the computer.** Unmarked files count as publisher material. Forgetting to mark a file is therefore safe.
4. **The model returns data, not a document.** It fills a JSON schema with tasks and solutions. Our layout turns it into a PDF. That keeps answers short, lets teachers edit single tasks and lets schools change the look.
5. **Do not trust the answer.** Each task is validated, simple arithmetic is recalculated with exact fractions, and unknown formulas are shown as text instead of being guessed.

The reasons for the chosen tools (Typst, NiceGUI, local search) and the rejected alternatives are in the [design document](../openspec/changes/add-python-backend/design.md).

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
    bildungsplan[bildungsplan.py]
    ki[ki.py]
    satz[satz.py]
    einstellungen[einstellungen.py]
  end
  M[modelle.py]
  I --> S --> F --> M
```

Layers are open: an interface may call a function module directly for a single step, such as listing layouts. If an action needs several steps, it belongs in `dienst.py`, so that both interfaces do the same thing.

Two rules are tested in `tests/test_aufbau.py`: nothing below the interfaces imports them, and the only link between them is that `uebung start` opens the window.

| Module | Responsibility |
|---|---|
| `cli.py` | Commands, options and printed output (Typer) |
| `gui.py` | The window (NiceGUI in a pywebview window) |
| `dienst.py` | Steps that belong together: create a sheet, save an edit, load a curriculum |
| `erzeugen.py` | Pick templates and standards, prepare and send the request, store the result |
| `ki.py` | Prompt, JSON schema, cost estimate, Eden AI and OpenRouter |
| `sammlung.py` | The collection of tasks in SQLite |
| `einlesen.py` | Text from PDF, DOCX, DOC, PPTX, PPT, MD and TXT, split into tasks |
| `suche.py` | Local ranking (BM25 over word stems and parts of compounds) |
| `bildungsplan.py` | Load the curriculum from the ministry's website, choose standards |
| `auftrag.py` | `uebung.toml`: details for a folder and a list of worksheets |
| `satz.py`, `layouts/` | Worksheet to PDF or PNG with Typst |
| `formeln.py` | Word formulas to LaTeX, LaTeX to Typst |
| `rechnen.py` | Recalculate simple terms |
| `einstellungen.py` | Settings, keys, cost log |
| `modelle.py`, `texte.py` | Shared data formats, shared wording |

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

- **Choosing.** `rangfolge` ranks tasks and standards against the request. Automatically, at most three tasks (4,000 characters together) and three standards are used. In the window the teacher can tick others.
- **Retrieval, not embeddings.** This is the idea of RAG with a local word search. It costs nothing and works offline, but it does not find synonyms.
- **Price.** `schaetze` returns an expected and a highest price. The highest price must fit into what is left of the monthly limit. Otherwise nothing is sent.
- **Checking.** `lies_antwort` validates each task alone, so one broken task does not lose the others.
- **Typesetting.** A layout is a folder with `layout.typ`. It is copied to a temporary folder together with `daten.json`, and Typst may read only that folder.

## Data on disk

| Where | What |
|---|---|
| `~/Unterricht/material/<title>/` | `blatt.json` (the source) and the PDFs made from it |
| `~/Unterricht/bildungsplan/importiert/` | Loaded curricula as JSON |
| `~/Unterricht/layouts/<name>/` | Custom layouts |
| Data folder: `einstellungen.json` | Settings |
| Data folder: `sammlung.sqlite` | Text of the tasks with path, checksum, origin, subject and class |
| Data folder: `speicher/` | Answers by hash of provider, model and request |
| Data folder: `kosten.jsonl` | One line per paid call |
| Keychain, service `uebungsblatt` | API keys |

The data folder is `~/Library/Application Support/uebungsblatt-cli` on a Mac. These environment variables override the defaults:

| Variable | Effect |
|---|---|
| `UEBUNGSBLATT_DATEN` | Another data folder |
| `UEBUNGSBLATT_EDEN_KEY`, `UEBUNGSBLATT_OPENROUTER_KEY` | Key without the keychain |

## Security and privacy rules

Keep these when you change something:

- `plane` refuses tasks marked `verlag`, whoever calls it. Do not rely on the interface to filter them.
- Text from files or the model reaches Typst only as data in `daten.json`. Formulas pass through `latex_nach_typst`, which rejects everything it does not know, because its result is evaluated.
- The window is a local web page. It listens on `127.0.0.1` only, refuses other host names and opens only with a random key created at each start.
- Eden AI is called at its EU address, and only models with an EU region are offered. OpenRouter requests carry `data_collection: deny`.
- Expected problems raise `Fehler` with one German sentence for the teacher. Anything else is a bug and may crash.

## Common changes

**Read another file format.** Add the extension to `FORMATE` and a branch in `lies_text` in `einlesen.py`. Return plain text with formulas as `$LaTeX$`. Splitting into tasks then works as for every other format.

**Add an AI provider.** Extend `Anbieter` in `modelle.py`, add name and address to `ANBIETER` in `ki.py` and a function like `_aus_eden` that reads its model list. Add a `modell_<name>` field in `einstellungen.py` and extend `Einstellungen.modell`. `Zugang` expects an API compatible with OpenAI's chat completions, including JSON schema output.

**Change the prompt.** Edit `REGELN` or `schreibe_anfrage` in `ki.py`. Both are part of the price. Old answers stay valid in the cache when only `REGELN` changes, because the hash covers the request but not the rules. Delete `speicher/` to test a new version.

**Add a field to a worksheet.** Extend `modelle.py` with a default so that old `blatt.json` files still load. If the model should fill it, add it to `schema` and `REGELN`. Pass it on in `daten` in `satz.py` and use it in `layout.typ`.

**Add an action to both interfaces.** Put it in `dienst.py` and call it from `gui.py` and `cli.py`. In the window, run slow work through `run.io_bound`, or the window freezes.

Larger changes are planned with OpenSpec first, see the [README](../README.md).

## Testing

| File | Covers |
|---|---|
| `test_einlesen.py` | Reading files, formulas |
| `test_kern.py` | Search, curriculum, recalculation, requests, layouts |
| `test_ablauf.py` | Whole path through the command line |
| `test_gui.py` | Whole path through the window by simulated clicks |
| `test_aufbau.py` | Direction of imports, nothing is paid for a missing layout |
| `fenster.py` | Opens the real window. Run by hand or by CI on macOS |
| `demo.py`, `bilder.cjs` | Demo and the screenshots of the manual |

Tests never use the network or a real key. `FalscherAnbieter` in `conftest.py` plays the AI and records what was sent. Sample files are in `tests/fixtures/` of the repository, shared with the Electron app.

CI (`.github/workflows/pruefen.yml`) runs lint and tests on Linux and macOS.

To renew the screenshots after a change to the window:

```sh
npm install && npx playwright install chromium     # once, in the main folder
cd backend
uv run python tests/demo.py                        # first terminal
node tests/bilder.cjs                              # second terminal
```

## Known limits

- No call with a real key has been made yet, so quality and true cost are unknown. Tests use a simulated provider.
- Reading and search have been tested with small sample files, not with a teacher's real collection.
- Scans, images and drawings are not read.
- Curriculum versions that exist only as PDF cannot be loaded. The import depends on the structure of the ministry's website.
- There is no Mac app bundle and no Canva import yet.

## Glossary

| German | English |
|---|---|
| Arbeitsblatt, Blatt | worksheet |
| Aufgabe, Teilaufgabe (`Item`) | task, part of a task |
| Auftrag (`auftrag.py`) | order: what a folder's `uebung.toml` asks for |
| `auftrag` in a task | instruction for the pupils |
| Bildungsplan, Fassung | curriculum, version (V1, V2, V3.0) |
| Bezug | reference to a standard, such as 3.1.1 (16) |
| Bereich | area of the curriculum |
| Dienst | service |
| einlesen | read in, import |
| erzeugen | generate |
| Fehler | expected error with a message for the user |
| Herkunft: eigen, offen, verlag | origin: own, open licence, publisher |
| Niveau G, M, E | level: basic, middle, advanced |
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
