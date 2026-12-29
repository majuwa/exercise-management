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

### Electron app in TypeScript

The app is written entirely in TypeScript. Electron provides the window, React the German interface, and electron-builder the Mac bundle, for Apple silicon first. The code avoids macOS-only functions so that a Windows build can follow.

An earlier version of this plan used Python with the browser engine built into macOS, because a Python converter for curriculum PDFs already existed. The ministry's website turned out to be the better source, which removed that reason. Electron was then preferred because it looks and behaves the same on every system.

| Option | Why not |
|--------|---------|
| Python with the system's browser engine | Smaller download, but the interface can differ between systems |
| Tauri | Smaller too, but adds Rust and has the same differences |
| SwiftUI | Most native, but only ever runs on Apple devices |

The main process holds everything sensitive: files, keys, network access and the rule that publisher text is never sent. The interface runs sandboxed without Node access and can only call a fixed list of typed functions. It cannot navigate away or load remote content. No local server is needed, so no port is open.

### Selection by the teacher instead of RAG

Curricula and exercises are not embedded or retrieved automatically. The teacher selects standards and tasks, helped by filters and a local keyword search, and only that selection is sent. Automatic retrieval would add an indexing step, tokens for passages that may not fit, and the risk of using the wrong standard. If a library outgrows keyword search, a local semantic index can be added for finding exercises without changing what is sent.

### Files instead of a database

Teaching data lives in `~/Unterricht`, using the folders `bildungsplan/`, `vorlagen/` and `material/` that the teacher's existing planning workflow uses. Worksheets are JSON files next to their PDFs. Settings, the encrypted key, the monthly cost log and the request cache live in the app's own data folder. One teacher's library is small enough to load into memory. SQLite was considered and would only make the files harder to inspect and back up.

### Curriculum import from the website

The importer reads the public pages of bildungsplaene-bw.de. A check on 28 December 2026 showed three cases:

- V1 and V2 plans, such as mathematics, German and Protestant religious education, use one page per competence area. Each table cell carries an identifier with subject, class band, standard number and level.
- V3.0 plans, such as biology, use a different structure on a single page, again with number and level in every cell.
- English and French V2 are published only as PDF. The app lists them as not importable. Reading them is a separate change.

The app therefore has two HTML readers. Formulas are present as LaTeX and are kept. Imports run only when the teacher asks, one page at a time with a pause, and the result is stored. After reading, the app checks the numbering and looks for empty cells, and marks incomplete standards as unconfirmed.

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

Both providers are reached through one HTTP client with a preset for each: base URL, model list, price source and extra options. The default is Eden AI at `https://api.eu.edenai.run/v3`. According to [its documentation](https://www.edenai.co/docs/v3/data-governance/eu-endpoint.md), this host lists only models available in the EU and answers with HTTP 451 instead of falling back. OpenRouter requests set `provider.data_collection` to `deny` and `require_parameters` to `true`. Eden AI's documentation does not state that the response contains the cost, so it is calculated from token counts and marked as an estimate unless the response reports it.

The starting default is `mistral-5-flash`, which Eden AI lists for the EU at about $0.08 in and $0.24 out per million tokens. The comparison in task group 5 confirms or replaces it. The setting accepts any model that supports JSON output.

Results are validated locally even with a schema, because both providers document that strict compliance varies.

### PDF with the built-in Chromium

The app builds an HTML page from the worksheet and prints it to PDF in a hidden window. KaTeX typesets the formulas. This needs no extra typesetting program. A trial with Typst also worked, but would add a second native component.

Generated text is always escaped. Only segments between dollar signs go to KaTeX, with its trust option off. If KaTeX cannot read a formula, the text is printed literally. The hidden window has JavaScript turned off and cannot load anything from the network.

### Checking solutions

Models make arithmetic mistakes. Simple calculations with one numeric answer are recomputed locally with exact fractions, and mismatches are highlighted. All other solutions stay marked as unchecked until the teacher confirms them. A second model call as a checker was rejected because it doubles the cost and is not reliable.

## Risks / Trade-offs

- [The website changes its structure] → Stored curricula stay usable, the import reports what it could not read, and tests run against saved excerpts.
- [Cheap models write weak German or wrong solutions] → Compare models on fixed sample requests before setting a default, recompute simple results, and require confirmation.
- [Teachers mark publisher material as their own] → The safe mark is the default and the import explains the rule. The app cannot verify the claim.
- [macOS blocks the unsigned app at first start] → The installation guide shows how to allow it once. Avoiding the warning needs a paid Apple developer account.
- [Mac-only parts cannot be tested in a Linux environment] → CI runs the test suite and starts the packaged app on a macOS runner.
