# Proposal

## Why

An AI writes tasks, solutions and slides, and it makes mistakes. The app recalculates simple arithmetic, but it cannot check word problems, ambiguous wording, the level or the fit to the curriculum. The teacher has to find all of that alone.

## What Changes

- An optional AI review after creating a worksheet or slides. A critical reviewer looks for mistakes and returns findings, each with its place and, where possible, a corrected text.
- The solutions are reviewed too. The reviewer solves every part itself before it compares.
- The teacher accepts or dismisses each finding. Nothing changes without a click.
- The review can also be started for a finished worksheet or slide deck, for example after editing.
- What the reviewer looks for is set in the settings, with one description each for worksheets, solutions and slides.
- The command line gets `uebung pruefen`, and `uebung neu`, `uebung folien` and `uebung los` get `--pruefen`.

The separate file with the solutions (`Lösungen.pdf`) exists already and stays as it is.

Out of scope: changing content without asking, several review rounds, a different model for the review, and a review of text that was changed in PowerPoint.

## Capabilities

### New Capabilities

- `ai-review`: critical review of worksheets, solutions and slides by an AI, with findings the teacher decides on.

### Modified Capabilities

None.

## Impact

- New module `pruefung.py`. `modelle.py`, `ki.py`, `erzeugen.py`, `dienst.py`, `einstellungen.py`, `gui.py` and `cli.py` are extended. No new dependency.
- With the review on, a worksheet or slide deck costs a second paid request.
- Existing worksheets, slide decks, settings and stored results stay valid.
