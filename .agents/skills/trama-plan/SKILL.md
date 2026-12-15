---
name: trama-plan
description: Splits the work into tasks by layer, defines the files each may edit and creates board cards. Use after the plan approval.
argument-hint: "[deliverable]"
allowed-tools: Read Write Grep Glob Bash(uv run Trama *)
---

1. Create `docs/plans/<deliverable>.md` using the `templates/plan.md` template.
2. List tasks by layer: backend, frontend, tests, docs.
3. Each task defines the files it may edit and the scope rules.
4. Create cards in the board: `uv run Trama board add <description>`.
5. Move to the Plan column with `uv run Trama board move <card> Plan`.

Without human in session (server): do not ask — record the assumption marked as "Default — review" and proceed.