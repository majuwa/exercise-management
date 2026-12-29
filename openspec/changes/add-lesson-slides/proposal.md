# Proposal

## Why

The app turns a request into worksheets, but the teacher still builds the slides for the same lesson by hand. The parts needed for slides are already there: search, curriculum standards, one checked request to a model, and typesetting.

## What Changes

- "Neues Blatt" gets a choice between worksheet and slides. Request, subject, class, levels, standards, templates, price and "Was wird gesendet?" work the same for both.
- One request creates a short deck for one lesson: title, opening question, explanation, worked example, tasks for the chosen levels, solutions and summary, with speaker notes.
- The deck is saved as an editable PowerPoint file and as a PDF.
- The app shows a preview and lets the teacher edit or delete single slides at no cost.
- The command `uebung folien` does the same in the terminal.

Out of scope: pictures and diagrams on slides, custom slide designs, animations, turning an existing worksheet into slides, and slides from `uebung.toml`.

## Capabilities

### New Capabilities

- `lesson-slides`: turning one request into an editable slide deck for a lesson.

### Modified Capabilities

None.

## Impact

- New modules for the slide deck and the PowerPoint file. `ki.py`, `erzeugen.py`, `dienst.py`, `satz.py`, `formeln.py`, `gui.py` and `cli.py` are extended.
- No new dependency: `python-pptx` and Typst are already installed.
- Depends on the change that adds local search by meaning. Implementation starts after it is merged, because both touch the choice of templates.
- Both user guides, the developer guide and the English texts of the app are extended.
