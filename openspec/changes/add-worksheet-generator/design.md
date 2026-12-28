# Design

## Context

See `proposal.md` for the motivation. The repository has no application code. These facts shape the approach:

- **School type.** The request says "Gesamtschule". In Baden-Württemberg this is read as Gemeinschaftsschule, which uses the Gemeinsamer Bildungsplan der Sekundarstufe I with the levels G, M and E.
- **Curriculum versions.** Biology, chemistry, physics, technology and AES have revised plans (V3.0) that take effect class by class from 2026/27. Mathematics and German are on V2. Several versions must therefore coexist.
- **Copyright.** According to a [2026 training deck for teachers from Rhineland-Palatinate](https://bildung.rlp.de/fileadmin/user_upload/imedia.bildung.rlp.de/Logos_und_Bilder/2026/Praesentationen/KI-Urheberrecht-Schulalltag_Dufeu.pdf), the nationwide agreement on copying in schools forbids entering content from textbooks into AI systems. This is a secondary source and not legal advice.
- **Providers.** Both offer a chat completions API with JSON schema output. Fees when buying credit are 5.5% for [OpenRouter Standard](https://openrouter.ai/pricing.md) and, [according to Eden AI](https://www.edenai.co/post/openrouter-eu-endpoint-vs-eden-ai), also 5.5% for Eden AI. OpenRouter includes EU routing only from its Business plan (8%). Eden AI says it includes it for self-serve customers.

## Goals / Non-Goals

**Goals:**

- One model call per worksheet, with everything else done locally.
- A teacher can install the app by dragging it into the Applications folder.
- The curriculum text in the app is the ministry's wording, never a model's paraphrase.

**Non-Goals:**

- Embeddings, vector search or agents.
- A hosted service.

## Decisions

### Desktop app with the browser engine built into macOS

The app is a `.app` bundle with its own window. The interface is a German single page in plain HTML, CSS and JavaScript, shown by pywebview in the WebKit engine that macOS already provides. A Python 3.12 server built with FastAPI runs inside the app and serves that page. PyInstaller builds the bundle on a macOS runner, for Apple silicon first.

| Option | Why not |
|--------|---------|
| Electron, as in VS Code and Joplin | Ships a complete Chromium, and the Python parts for curriculum import and PDF would have to be bundled as well or rewritten |
| Tauri | Uses the system engine too, but adds Rust and still needs Python bundled |
| SwiftUI | Most native, but needs a rewrite and only ever runs on Apple devices |
| Page in the normal browser | Least work, but needs a start script and feels less like an app |

Keeping the interface as a web page means it can be tested in a normal browser and moved to Electron or Tauri later without being rewritten.

The internal server listens on `127.0.0.1` with a random port. It checks the `Host` and `Origin` headers and requires a token created at start, so that websites open in the teacher's browser cannot trigger paid requests.

### Selection by the teacher instead of RAG

Curricula and exercises are not embedded or retrieved automatically. The teacher selects standards and tasks, helped by filters and a local keyword search, and only that selection is sent. Automatic retrieval would add an indexing step, tokens for passages that may not fit, and the risk of using the wrong standard. If a library outgrows keyword search, a local semantic index can be added for finding exercises without changing what is sent.

### Files instead of a database

Data lives in `~/Unterricht`, using the folders `bildungsplan/`, `vorlagen/` and `material/` that the teacher's existing planning workflow uses. Worksheets are JSON files next to their PDFs. The monthly cost log is a local file. One teacher's library is small enough to load into memory. SQLite was considered and would only make the files harder to inspect and back up.

### Curriculum import from the website, PDF as fallback

The importer reads the public pages of bildungsplaene-bw.de. A check on 28 December 2026 found that they are a better source than the PDFs:

- Mathematics (V2) and Protestant religious education (V1) use one page per competence area. Each table cell carries an identifier with subject, class band, standard number and level.
- Formulas in mathematics are present as LaTeX.
- Biology (V3.0) uses a different structure on a single page, again with number and level in every cell.

The app therefore needs two HTML readers, one for V1 and V2 and one for V3.0. Imports run only when the teacher asks, one page at a time with a pause, and the result is stored.

The PDF fallback builds on the teacher's existing converter. That converter was tested on Protestant religious education and stopped with an error on the mathematics PDF, so it needs work before it can serve other subjects. Entries that cannot be read reliably are marked as unconfirmed.

### One compact request

| Part | Approximate tokens |
|------|-------------------:|
| Fixed rules and output schema | 800 |
| Three or four standards with levels | 350 |
| Selected exercise parts | 800 |
| Instruction | 100 |
| **Input** | **about 2,050** |
| Three tasks, three levels, with solutions | **about 1,000 output** |

These are estimates from a hand-written sample, not measurements. At the [OpenRouter prices](https://openrouter.ai/api/v1/models) listed on 27 December 2026, this comes to about 0.04 US cents with `mistralai/mistral-5-flash` ($0.084 in, $0.24 out per million tokens) and about 1.4 US cents with `openai/gpt-6.2-sol` ($2 in, $10 out). Reasoning tokens are billed as output and can multiply this, so reasoning is set to the lowest level the model allows.

Measures that keep the request small:

- The model returns content as compact JSON and never layout.
- Shared task text is returned once, with only the differences per level.
- Source text is cleaned of headers, footers and repeated spaces.
- `max_tokens` is set from the number of tasks and levels.
- Regenerating one task sends that task and its standards, not the whole sheet.
- Identical requests are answered from a local cache keyed by a hash of provider, model and request.

Prompt caching by the provider is not relied on, because requests this short may fall below the providers' minimum sizes.

### One client, two presets

Both providers are reached through one HTTP client with a preset for each: base URL, model list, price source and extra options. The default is Eden AI at `https://api.eu.edenai.run/v3`. OpenRouter requests set `provider.data_collection` to `deny` and `require_parameters` to `true`. Eden AI's documentation does not state that the response contains the cost, so it is calculated from token counts and marked as an estimate unless the response reports it.

The default model is chosen by the comparison in task group 5, from the inexpensive models offered in the EU. The setting accepts any model that supports JSON output.

Results are validated locally even with a schema, because both providers document that strict compliance varies.

### PDF with Typst

The Typst Python package creates the PDF from the worksheet JSON and one template. In a trial, a six-page sample with formulas took about 0.1 seconds. LaTeX needs a multi-gigabyte installation, and HTML-to-PDF needs a browser engine and has weaker formula support.

The trial also showed that generated text must not be evaluated as Typst markup: a solution consisting of "=" disappeared because it was read as a heading. Text is therefore passed as strings. Only segments between dollar signs are evaluated, in math mode, after a check against a list of allowed symbols and functions. Anything that fails the check is printed literally.

### Checking solutions

Models make arithmetic mistakes. Simple calculations with one numeric answer are recomputed locally with exact fractions, and mismatches are highlighted. All other solutions stay marked as unchecked until the teacher confirms them. A second model call as a checker was rejected because it doubles the cost and is not reliable.

## Risks / Trade-offs

- [The website changes its structure] → Stored curricula stay usable, tests run against saved pages, and the PDF import remains.
- [A PDF layout breaks the fallback] → Self-checks, visible unconfirmed entries, and manual correction.
- [Cheap models write weak German or wrong solutions] → Compare models on fixed sample requests before setting a default, recompute simple results, and require confirmation.
- [Teachers mark publisher material as their own] → The safe mark is the default and the import explains the rule. The app cannot verify the claim.
- [macOS blocks the unsigned app at first start] → The installation guide shows how to allow it once. Avoiding the warning needs a paid Apple developer account.
- [WebKit behaves differently from the Chromium used in browser tests] → The browser tests also run in WebKit.
- [Mac-only parts cannot be tested in a Linux environment] → CI runs the test suite and starts the packaged app on a macOS runner.
