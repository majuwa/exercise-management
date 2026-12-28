# Proposal

> Paused. The active direction is `add-python-backend`.

## Why

Teachers at Gemeinschaftsschulen in Baden-Württemberg spend a lot of time turning existing exercises into new ones that match the Bildungsplan and the three levels G, M and E. General chat tools can help, but they need the curriculum pasted in every time, invent standards, produce text that still has to be laid out, and hide what each request costs.

## What Changes

- A desktop app for the MacBook with its own window, a German interface, and nothing else to install.
- The teacher picks a subject and the app loads its Bildungsplan once from the ministry's website. The app reads the standards locally, word for word, for each level.
- The teacher keeps their own exercises (PDF, Word, text) in a local library.
- To create a worksheet, the teacher selects standards and exercises, describes what should change and how, and checks the estimated cost before sending.
- The result is an editable set of tasks with solutions. Single tasks can be regenerated without paying for the whole sheet again.
- The app lays the sheet out itself and saves a PDF for each chosen level, plus a separate solutions PDF.
- Model access runs through Eden AI or OpenRouter, switchable in the settings.
- Material marked as publisher content is never sent to a model.

Out of scope for this change: importing curricula from PDF, scanned exercises without a text layer, generated images and diagrams, pupil accounts, grading, several teachers sharing one library, automatic updates, an Apple-signed release, and Windows or Linux releases.

## Capabilities

### New Capabilities

- `desktop-app`: installing, starting and quitting the app on a Mac.
- `curriculum-library`: importing Bildungsplan subjects and browsing their standards by subject, class band and level.
- `exercise-library`: importing, tagging, and selecting the teacher's existing exercises, including their usage rights.
- `worksheet-generation`: turning a selection and an instruction into tasks with solutions, and revising them.
- `worksheet-pdf`: producing printable worksheets and solutions from generated tasks.
- `model-routing`: provider choice, key storage, data protection rules, and cost control.

### Modified Capabilities

None.

## Impact

- The repository holds no application code yet, so this adds the first application, its tests and its CI.
- New dependencies: Electron, TypeScript, React, an HTML parser, readers for PDF and Word files, and KaTeX for formulas.
- External services: bildungsplaene-bw.de for importing curricula, and Eden AI or OpenRouter, using the teacher's own key and credit.
- The data folder follows the layout of the existing `Unterricht` folder, so curricula already converted to Markdown can be reused.
