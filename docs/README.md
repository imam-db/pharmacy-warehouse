# Document map

| Document | Contents |
| --- | --- |
| [../CHANGELOG.md](../CHANGELOG.md) | **What** changed, per change or PR; newest first |
| [adr/](adr/README.md) | **Why** big decisions were made |
| [specs/](specs/) | Technical detail of features, written before implementation |
| [roadmap.md](roadmap.md) | Plan by phase and its status |
| [erd-oltp.md](erd-oltp.md) | ERD of the Postgres OLTP schema |
| [star-schema.md](star-schema.md) | Data flow, star schema diagram and the grain of each fact |
| [architecture.svg](architecture.svg) | Architecture diagram for the README and the portfolio card |
| [../analysis/README.md](../analysis/README.md) | Findings of the 10 business analyses |

## Workflow

1. Medium or larger features: write or update the spec in `docs/specs/` first.
2. Decisions that are hard to undo later: write a new ADR (do not edit an accepted ADR).
3. Work on a branch, update `CHANGELOG.md` in the same commit, update the status in `roadmap.md`.
