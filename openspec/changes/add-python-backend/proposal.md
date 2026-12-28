# Proposal

## Why

The Electron app asks the teacher to pick every standard and every template task by hand. The teacher wants new worksheets to come out of the existing collection automatically, and wants a Python backend with a command line first. The interface follows on top of the same backend, bundling later.

## What Changes

- A Python backend in `backend/` with the command `uebung`.
- Whole folders of worksheets are read: PDF, DOCX, DOC, PPTX, PPT, Markdown and text.
- For a request such as "Bruchrechnung, Thema Fußball", the backend finds matching tasks and curriculum standards itself. The teacher sees the choice and the cost before anything is sent.
- PDFs are typeset from layout templates that the teacher can copy and change.
- The Electron app stays in the repository, unchanged and paused. This change replaces `add-worksheet-generator` as the active direction.

- A graphical interface in its own window, started with `uebung start`.

Out of scope: bundling as a Mac app, Canva import, scans, generated pictures, and search with embeddings.

## Capabilities

### New Capabilities

- `worksheet-collection`: reading folders of existing worksheets and searching their tasks.
- `automatic-worksheets`: turning one request into a finished worksheet.
- `layout-templates`: custom layouts for the PDFs.
- `graphical-interface`: using the backend without the command line.

### Modified Capabilities

None.

## Impact

- New Python package with its own tests and CI job. The Electron build in CI runs only when started by hand.
- Old DOC and PPT files need LibreOffice. On a Mac, DOC also works without it.
- Curriculum files keep the format of the Electron app, so either can read them.
