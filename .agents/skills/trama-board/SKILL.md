---
name: trama-board
description: Manages the Kanban board: create, move and delivery cards. Use to visualize the workflow and limit WIP.
argument-hint: "[action] <card> <column>"
allowed-tools: Read Write Grep Glob Bash(uv run Trama *)
---

1. Add a card: `uv run Trama board add "<description>"`.
2. Move a card: `uv run Trama board move <card> <column>`.
3. List the board: `uv run Trama board list`.
4. Remove a card: `uv run Trama board remove <card>`.

Without human in session (server): do not ask — record the assumption marked as "Default — review" and proceed.