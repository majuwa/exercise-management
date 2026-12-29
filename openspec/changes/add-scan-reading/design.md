# Design

## Decisions

- On macOS the text recognition of the system (Apple Vision, via `pyobjc-framework-Vision`, installed only on macOS) is used. Elsewhere Tesseract, if installed. PDF pages without a text layer are rendered with the library pdfplumber already brings.
- Recognised text is marked in the collection, because it can contain mistakes. Formulas such as fractions often come out wrong; the teacher corrects the text before using it as a template.
- A corrected text stays until the file itself changes.
- Alternative rejected: a vision model. It costs money per page and sends whole pages, possibly with pupils' names, to a provider. It can be added later as a choice.
- Recognised tasks are never chosen or ticked automatically until the teacher has looked at the text and saved it. This keeps pupils' names on scans from being sent unseen.
- Photos in a folder are read only when photos are switched on for the import, or when the file itself is picked.
- Reader version and file hash are stored separately. A corrected text is never overwritten while the file is unchanged.
- Vision gets `de-DE` and its text boxes are merged into lines, top to bottom, before splitting into tasks. HEIC without macOS is reported.
