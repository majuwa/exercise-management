# Design

## Decisions

- Pictures are stored once by content hash in the data folder; the task text holds a marker `[Bild:<hash>]`. Markers are removed from search texts and from requests. A finished worksheet copies its pictures into its own folder `bilder/`, so it stays complete when the collection changes.
- Only formats Typst can draw (PNG, JPEG, GIF, SVG, WebP) are kept; others are reported in the import report. Very small pictures (logos, bullets) and very large files are skipped.
- Files already in the collection are read again once, because the stored checksum includes a reader version.
- A drawing is data, never code: kind, numbers, labels. The app validates the values (for example the triangle inequality, limits on size) and draws with Typst's own shapes, without extra packages. A task with an invalid drawing counts as incomplete and is requested once more.
- The schema contains the drawing and picture fields only when switched on, so other requests stay as they are and cost the same.
- Alternative rejected: sending pictures to a vision model. It costs tokens on every use and limits the choice of models.
- Every kept picture is decoded and saved again as PNG or JPEG (Pillow), so Typst and Word accept it and a broken file is noticed on import. PDF pictures are rendered from the page area. Scans filling a page and pictures repeated on every page are not kept. EMF, WMF, SVG and Word shapes are reported.
- Scan detection and removal of headers run on the text without markers. Markers do not enter task titles, length limits or duplicate detection.
- Drawings are one flat top-level list (`nr`, `niveau`, `art`, `werte`, `namen`), not repeated per level in the schema. The rules get their own paragraph only when drawings are on.
- The request hash includes rules and schema when drawings or pictures are on.
- A custom layout that does not mention a feature the sheet uses (drawing, picture, group, checklist, word list, exam) is replaced by the built-in layout. The drawing code always comes from the app.
- The AI review gets drawing values and picture descriptions when present, so it does not report them as missing.
