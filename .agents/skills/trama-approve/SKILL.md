---
name: trama-approve
description: Records human approval in three gates: Spec, Plan and Pull Request. Use /trama approve <gate> to register.
argument-hint: "<gate-name>"
allowed-tools: Read Write Grep Glob Bash(uv run trama *)
---

1. Record the Spec approval with `uv run Trama approve spec`.
2. Record the Plan approval with `uv run Trama approve plan`.
3. Record the PR approval with `uv run Trama approve pr`.
4. All approvals are recorded in .trama/approvals/ with date, time and responsible person.

Without human in session (server): do not ask — approval only occurs via human terminal.