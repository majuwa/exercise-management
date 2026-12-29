# Proposal

## Why

Teachers write exams from the same material as worksheets. An exam also needs points, a working time and a way to grade it. A worksheet from the app has none of these, so the teacher adds them by hand and adds up the points.

## What Changes

- "Neues Blatt" gets a third choice, "Klassenarbeit", beside worksheet and slides. The teacher also enters the working time and the permitted aids.
- One request creates tasks with points for each part and a short note on what the points are for.
- The PDF for each level shows working time, aids, points and space for points and grade. The solutions PDF shows the notes and the grading key converted to points.
- The grading key is a setting and can be changed for each exam. Empty means points only.
- Points and details can be edited at no cost. The AI review knows points and working time and has its own editable description for exams.
- `uebung klassenarbeit` does the same in the terminal.

Out of scope: versions A and B of the same exam, turning a finished worksheet into an exam, entering pupils' results, converting grades between levels, and exams from `uebung.toml`.

## Capabilities

### New Capabilities

- `exams`: turning one request into an exam with points, working time and grading key.

### Modified Capabilities

None.

## Impact

- New module `arbeit.py`. `modelle.py`, `ki.py`, `erzeugen.py`, `pruefung.py`, `satz.py`, the built-in layout, `gui.py` and `cli.py` are extended.
- Stored worksheets and requests for worksheets and slides stay unchanged.
- Both user guides, the developer guide and the English texts are extended.
