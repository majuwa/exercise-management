# Design

## Decisions

- `python-docx` writes the files. Formulas use the existing LaTeX to OMML conversion. Drawings are rendered to PNG with Typst, so there is one place that draws.
- The Word look follows the built-in layout but is not identical. A file the teacher changed is not overwritten; the new one gets a number.
- Alternative rejected: converting the PDF, which gives badly editable documents.
- Pictures are already PNG or JPEG after import.
