# Übungsblatt

Erstellt für Lehrkräfte an Gemeinschaftsschulen in Baden-Württemberg neue Arbeitsblätter aus vorhandenen Arbeitsblättern und dem Bildungsplan, als PDF für die Niveaus G, M und E mit getrennten Lösungen.

- **[Handbuch](docs/handbuch.md)** für Lehrkräfte: installieren, einrichten, Arbeitsblätter erstellen, mit Bildern ([English version](docs/user-guide.md))
- **[Developer guide](docs/developer-guide.md)** (Englisch): Aufbau, Ideen, Tests

![Vorschau eines Arbeitsblatts](docs/bilder/6-vorschau.png)

Der Code ist in Python geschrieben und liegt in `backend/`. Mit einer echten KI wurde sie noch nicht erprobt, siehe [Known limits](docs/developer-guide.md#known-limits).

## Spec-driven workflow (OpenSpec)

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) before they are implemented.

Install the CLI (needs Node.js 22.20 or newer):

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
