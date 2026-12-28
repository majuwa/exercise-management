# exercise-management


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
