# Design

## Context

See proposal.md for the motivation. A worksheet is a checked `Blatt` object, stored as `blatt.json` and typeset by a Typst layout. The model only fills a JSON schema. Slides follow the same pattern.

Checked while planning, with a hand-written deck of five slides:

- `python-pptx` cannot write equations, but its XML can be extended. A text box with equations is wrapped in `mc:AlternateContent` with a text-only copy as fallback. LibreOffice 24.2 opens the file and shows the fallback.
- **Not checked:** PowerPoint and Keynote. [Apple lists equations as supported](https://apple.com/keynote/compatibility) when Keynote imports a presentation.
- The app's own PPTX reader skips such text boxes completely, because `python-pptx` does not list them. This also affects presentations that teachers made in PowerPoint with equations.

## Goals / Non-Goals

**Goals:** the same path and the same safeguards as for worksheets, one paid request, files that work without the app.

**Non-Goals:** identical pixels in PowerPoint and PDF, a general presentation editor.

## Decisions

### PowerPoint and PDF from the same data

| Option | Assessment |
|---|---|
| **PowerPoint and PDF** | Teachers can change slides in the program they know. The preview needs a Typst design anyway, so the PDF costs almost nothing extra |
| PDF only | Least code, but slides can only be changed in the app |
| PowerPoint only | The preview would need LibreOffice, which most Macs do not have |
| Convert Typst to PPTX | [touying-exporter](https://touying-typ.github.io/docs/external/touying-exporter) writes slides as images. [typ2pptx](https://pypi.org/project/typ2pptx/) keeps text, but draws display formulas as shapes, and its author warns of many conversion errors |

### The model returns slides as data

`Folie` has a kind (`frage`, `erklaerung`, `beispiel`, `aufgaben`, `merke`), a title, a list of points, tasks per level with solution, and a note. `Foliensatz` holds the slides and the same details as `Blatt`. The title slide and the solution slides are added locally and cost no tokens. Limits in the prompt (at most five points, about 90 characters each) keep answers short and slides readable. Slides are validated one by one, as tasks are today.

Slides have their own rules and schema. `schaetze`, `Zugang.frage` and `erzeuge` currently use the worksheet's `REGELN`, schema and size estimate directly, so these become parameters. Worksheet requests must stay byte for byte the same, so that stored results stay valid.

### Own file name, same folder

A deck is stored in `~/Unterricht/material/<title>/` with `folien.json`, `Folien.pptx` and `Folien.pdf`. The list "Arbeitsblätter" shows both kinds with a label. `folien.json` also holds the checksum of the PowerPoint file last written. If the file on disk differs, the next save writes `Folien (2).pptx` instead of overwriting.

### Formulas

`formeln.py` gets `latex_nach_omml` beside `latex_nach_typst`, for the same set of commands and with the same rule: anything unknown raises an error and is shown as text. The way back exists already (`omml_nach_latex`), so tests can convert in both directions. A general MathML converter would accept more than Typst does, and the two files would then differ.

### Simple design with real placeholders

The PowerPoint file uses title and content placeholders in 16:9, so that a teacher can apply a school design in PowerPoint. Tasks for several levels stand side by side in boxes. The Typst design imitates this look. Custom slide designs wait until somebody needs them.

### Splitting long content locally

The number of lines is estimated from the text length with a safety margin. Content beyond it moves to another slide with the same title. PowerPoint's automatic shrinking is not used, because it only takes effect once the text is edited there.

## Risks / Trade-offs

- PowerPoint could report the file as damaged because of the equations → open a sample deck in PowerPoint and Keynote on a Mac before building the rest (task 1.1). If it fails, formulas become pictures.
- PowerPoint and PDF can differ slightly in line breaks → conservative line estimate, and the guide says so.
- The quality of the slides is unknown until a real key is used → same open point as for worksheets.
- Pictures are missing on slides → the research on pictures in the search change decides whether and how they follow.
