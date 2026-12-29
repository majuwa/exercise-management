# Übungsblatt

Creates new worksheets for teachers at Gemeinschaftsschulen in Baden-Württemberg from their existing worksheets and the state curriculum (Bildungsplan). The result is a PDF for each of the levels G, M and E, with separate solutions. It also creates exams with points and a grading key, and slides for a lesson, as an editable PowerPoint file and a PDF. It can do slides, worksheet and homework in one step, make a second group, a practice sheet or a simple-language version from a finished sheet, add drawings with exact values, and save as Word. It reads PDF, Word, PowerPoint, text, photos and scans. If you like, an AI reviews the result and its solutions.

- **User guide** with pictures: [English](docs/user-guide.md) · [Deutsch](docs/handbuch.md)
- **[Developer guide](docs/developer-guide.md):** architecture, ideas, tests

![Preview of a worksheet](docs/bilder/en/6-vorschau.png)

The app shows its texts in German or English. The worksheets and slides are in German.

## Development

The code is written in Python and is in [`backend/`](backend/README.md). The quality of the tasks with a real AI has not been tested, see [Known limits](docs/developer-guide.md#known-limits).

New features and changed behaviour are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) before they are implemented. It needs Node.js 22.20 or newer:

```sh
npm install -g @fission-ai/openspec@2.4.2
```

Then, in Claude Code:

| Step | Command | Result |
|------|---------|--------|
| Think it through (optional) | `/openspec-explore` | Discussion, no code |
| Propose | `/openspec-propose "your idea"` | Proposal, specs, design and tasks in `openspec/changes/<name>/` |
| Revise (optional) | `/openspec-update-change` | Planning documents updated |
| Implement | `/openspec-apply-change` | Tasks carried out |
| Archive | `/openspec-archive-change` | Specs merged into `openspec/specs/`, change moved to `openspec/changes/archive/` |

`/openspec-sync-specs` merges a change's specs without archiving it. Project-wide rules for the planning documents go in `openspec/config.yaml`.
