# Tasks

## 1. Foundation

- [x] 1.1 Create the Electron project in TypeScript with a sandboxed window and a German start page; verify with an automated start of the app
- [x] 1.2 Limit the interface to typed functions, block navigation and remote content, and allow one running copy; verify with tests
- [x] 1.3 Add data folder handling for `~/Unterricht` with a configurable path; verify with tests that existing files are never overwritten
- [ ] 1.4 Add GitHub Actions running type checks and tests on macOS and Linux; verify that both jobs pass

## 2. Worksheet model and PDF

- [x] 2.1 Define the worksheet format with shared text, level versions and solutions; verify with tests for valid and invalid samples
- [x] 2.2 Build the page templates for pupil and solution PDFs; verify that pupil PDFs contain no solutions
- [x] 2.3 Print text literally and typeset formulas with KaTeX; verify with tests for "=", HTML code and broken formulas
- [x] 2.4 Add options for font size and level display; verify that the neutral option leaves no level letter in the PDF text

## 3. Curriculum library

- [x] 3.1 Read V1 and V2 curriculum pages; verify at least ten mathematics and ten religious education standards word for word against the site
- [x] 3.2 Read V3.0 curriculum pages; verify at least ten biology standards word for word against the site
- [x] 3.3 Read curricula stored as Markdown in the `Unterricht` folder; verify with a sample
- [x] 3.4 Add the import report, unconfirmed entries, correction and version labels; verify with a deliberately damaged sample
- [x] 3.5 Build the page for importing, filtering, searching and reading standards; verify with a test in the app

## 4. Exercise library

- [x] 4.1 Extract text from PDF, DOCX, Markdown and text files and detect scans; verify with one sample per type
- [x] 4.2 Split files into selectable parts; verify that an eight-task sample yields eight parts
- [x] 4.3 Add rights marks, with publisher material as the default, and tags; verify that publisher text can never enter a request
- [x] 4.4 Build the library page with keyword search; verify importing, marking, searching and filtering with a test in the app
- [ ] 4.5 Keep Word equations and automatic numbers, read DOC files on macOS, and let the teacher remove exercises; verify with a numbered sample with fractions and on the macOS runner

## 5. Model access and generation

- [x] 5.1 Build the client with Eden AI and OpenRouter presets; verify request contents against a local fake server
- [x] 5.2 Store keys encrypted; verify that keys never appear in plain text in files, logs or the interface
- [x] 5.3 Build the compact request and its preview; verify that the preview equals the request and the sample stays under 2,500 input tokens
- [x] 5.4 Validate results and retry at most once; verify with malformed and incomplete answers
- [x] 5.5 Add the cost estimate, cost log, monthly limit and local cache; verify with tests for a reached limit and a repeated request
- [x] 5.6 Recompute simple calculations with exact fractions; verify that wrong sample solutions are highlighted
- [ ] 5.7 Compare three inexpensive models on ten fixed requests with a real key; record cost, errors and the chosen default in `docs/models.md`

## 6. Teacher workflow

- [x] 6.1 Build the page for selecting, instructing, previewing and generating; verify with a test in the app against the fake server
- [x] 6.2 Add editing, single-task regeneration and solution confirmation; verify that hand edits to other tasks remain
- [x] 6.3 Save, reopen and export worksheets offline; verify with the fake server stopped
- [ ] 6.4 Package the app as a disk image and write a German installation guide; verify that the packaged app starts on the macOS runner

## 7. Integration check

- [ ] 7.1 Run the whole workflow with a curriculum imported from the website, a real exercise and a real key; verify the PDFs and compare actual cost with the estimate
