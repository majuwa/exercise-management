# Tasks

## 1. PowerPoint file

- [ ] 1.1 Open the sample deck in PowerPoint and Keynote on a Mac; verify that no repair message appears and that formulas are shown
- [x] 1.2 Convert LaTeX to PowerPoint equations; verify by converting there and back and that unknown commands raise an error
- [x] 1.3 Read text boxes with equations from PPTX files; verify with a file that contains one
- [x] 1.4 Add the data format for decks and write the PPTX with titles, notes, level boxes, solution slides and continuation slides; verify by reading the file back

## 2. PDF and preview

- [x] 2.1 Typeset the same deck with Typst; verify that both files have the same slides in the same order and that the PDF has no notes

## 3. Generation

- [x] 3.1 Make rules, schema and size estimate parameters of the request; verify that the request for a worksheet is unchanged
- [x] 3.2 Request, check, store and reuse a deck; verify one request, one repeat for missing slides and the monthly limit against the simulated provider
- [x] 3.3 Save decks and later edits, and keep files changed in PowerPoint; verify with a changed file

## 4. Interfaces

- [x] 4.1 Add `uebung folien` and describe it in both user guides; verify the whole path through the command line
- [x] 4.2 Add the choice between worksheet and slides, the preview and editing to the window, in German and English; verify with simulated clicks and the translation test
- [x] 4.3 Extend both user guides with new screenshots, and the developer guide; verify that every step works in the demo

## 5. Whole path

- [ ] 5.1 Run all tests on Linux and macOS; verify that both CI jobs pass
- [ ] 5.2 Create a deck with a real key; verify content, price and formulas on a Mac
