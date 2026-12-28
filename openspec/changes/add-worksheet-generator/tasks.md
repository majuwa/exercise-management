# Tasks

## 1. Foundation

- [ ] 1.1 Create the Python project with uv, a FastAPI server bound to `127.0.0.1`, and an empty German start page; verify that a test receives the page
- [ ] 1.2 Add the start token and the `Host` and `Origin` checks; verify with tests that foreign origins and missing tokens are refused
- [ ] 1.3 Add data folder handling for `~/Unterricht` with a configurable path; verify with tests that existing files are never overwritten
- [ ] 1.4 Add GitHub Actions running lint and tests on macOS and Linux, with browser tests in WebKit; verify that both jobs pass
- [ ] 1.5 Show the page in a native window and package it as a `.app`; verify that the bundle starts on the macOS runner and that quitting ends the server

## 2. Worksheet model and PDF

- [ ] 2.1 Define the worksheet JSON schema with task types, shared text, level versions and solutions; verify with tests for valid and invalid samples
- [ ] 2.2 Build the Typst template for pupil and solution PDFs; verify by rendering G, M and E samples and checking that pupil PDFs contain no solutions
- [ ] 2.3 Print text literally and allow only checked formulas; verify with tests for "=", "#", file-reading attempts and broken formulas
- [ ] 2.4 Add options for font size and level display; verify that the neutral option leaves no level letter in the PDF text

## 3. Curriculum library

- [ ] 3.1 Read V1 and V2 curriculum pages from the website; verify at least ten mathematics and ten religious education standards word for word against the site
- [ ] 3.2 Read V3.0 curriculum pages; verify at least ten biology standards word for word against the site
- [ ] 3.3 Bring in the existing PDF converter as fallback, fix its error on mathematics, and read existing Markdown curricula; verify that PDF and website imports of mathematics agree or that differences are marked as unconfirmed
- [ ] 3.4 Add the import report, unconfirmed entries, correction and version labels; verify with a deliberately damaged sample
- [ ] 3.5 Build the page for filtering, searching and selecting standards; verify with a browser test

## 4. Exercise library

- [ ] 4.1 Extract text from PDF, DOCX, Markdown and text files and detect scans; verify with one sample per type
- [ ] 4.2 Split files into selectable parts; verify that an eight-task sample yields eight parts
- [ ] 4.3 Add rights marks, with publisher material as the default, and tags; verify that publisher text can never enter a request
- [ ] 4.4 Build the library page with keyword search; verify importing, marking, searching and filtering with a browser test

## 5. Model access and generation

- [ ] 5.1 Build the client with Eden AI and OpenRouter presets; verify request contents against a local fake server
- [ ] 5.2 Store keys in the macOS keychain; verify that keys never appear in files, logs or responses
- [ ] 5.3 Build the compact request and its preview; verify that the preview equals the request and the sample stays under 2,500 input tokens
- [ ] 5.4 Validate results and retry at most once; verify with malformed and incomplete answers
- [ ] 5.5 Add the cost estimate, cost log, monthly limit and local cache; verify with tests for a reached limit and a repeated request
- [ ] 5.6 Recompute simple calculations with exact fractions; verify that wrong sample solutions are highlighted
- [ ] 5.7 Compare three inexpensive models on ten fixed requests with a real key; record cost, errors and the chosen default in `docs/models.md`

## 6. Teacher workflow

- [ ] 6.1 Build the page for selecting, instructing, previewing and generating; verify with a browser test against the fake server
- [ ] 6.2 Add editing, single-task regeneration and solution confirmation; verify that hand edits to other tasks remain
- [ ] 6.3 Save, reopen and export worksheets offline; verify with the network disabled
- [ ] 6.4 Attach the packaged app as a disk image to a GitHub release and write a German installation guide; verify that the image opens and the app starts on the macOS runner

## 7. Integration check

- [ ] 7.1 Run the whole workflow with a curriculum imported from the website, a real exercise and a real key; verify the PDFs and compare actual cost with the estimate
