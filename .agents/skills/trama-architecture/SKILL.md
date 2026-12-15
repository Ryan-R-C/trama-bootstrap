---
name: trama-architecture
description: Documents the tech stack, layers and architecture decisions in docs/adr. Use when defining the framework, database and project patterns.
argument-hint: "[stack-or-description]"
allowed-tools: Read Write Grep Glob Bash(uv run Trama *)
---

1. Create `docs/adr/<id>-<title>.md` following the `templates/adr.md` template.
2. Describe the reason for the choice, rejected alternatives and consequences.
3. Relate to specs and plans that depend on this architecture.
4. Move the card to the Architecture column with `uv run Trama board move <card> Architecture`.

Without human in session (server): do not ask — record the assumption marked as "Default — review" and proceed.