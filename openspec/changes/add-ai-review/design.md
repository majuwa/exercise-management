# Design

## Context

See proposal.md for the motivation. The app promises one paid request per worksheet, a price before sending, and a monthly limit. It does not trust the model: answers are validated piece by piece, and the teacher decides.

## Goals / Non-Goals

**Goals:** find mistakes the local check cannot find, at a low and visible price, without ever losing a finished worksheet.

**Non-Goals:** replacing the teacher's own check, and a perfect result by letting models discuss.

## Decisions

### One review request, not one per topic

| Option | Assessment |
|---|---|
| **One request for tasks and solutions together** | The content is sent once. The reviewer needs the task anyway to judge the solution |
| One request each for tasks and solutions | Sends the tasks twice, for little gain |
| Review as part of the creating request | Free of extra input, but a model rarely criticises what it is just writing |

### Findings, not a new version

The model returns only findings: place, problem and the corrected text of that one field. This is short, and the teacher sees exactly what would change. A rewritten worksheet would cost as much as a new one and could bring new mistakes.

### Solve first, then compare

The request lists all tasks first and the solutions after them. The answer starts with a field for the reviewer's own results, before the findings. Models that run without reasoning would otherwise have no room to calculate. The field is not kept.

### The app checks the reviewer too

A finding whose place does not exist becomes a general remark. If the app can recalculate a task and the suggested solution is wrong, the suggestion is dropped and only the remark stays. An unreadable answer is reported as a failed review, never as "no findings".

### Findings refer to a text, not only to a place

Each finding keeps the text it refers to. If that text has changed since, the finding is no longer shown. Findings are stored in `blatt.json` or `folien.json`, together with a checksum of the reviewed content, so the app can say that something changed after the review.

### Off by default

The review roughly adds half the price again. The box is next to the button for creating, its price is shown, and the app remembers the choice.

### Fixed rules and editable description

The form of the answer is fixed in the code. The teacher edits only what to look for. An empty field means the built-in description, so later improvements reach everybody who has not changed it.

## Risks / Trade-offs

- The same model reviews its own work and can miss its own mistakes → the guide says that the review does not replace the teacher's check.
- A reviewer told to be critical invents problems → every finding needs a click, and the rules ask for real defects only.
- The review fails after the worksheet was paid for → files are written first, and the review can be started again.
