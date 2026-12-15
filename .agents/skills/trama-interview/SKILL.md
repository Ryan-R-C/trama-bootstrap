---
name: trama-interview
description: Conducts the initial project or feature interview and records briefing and objectives in docs/spec/. Use when someone describes an idea or pastes a task without spec.
argument-hint: "[project theme]"
allowed-tools: Read Write Grep Glob Bash(uv run Trama *)
---

1. If `docs/spec/00-briefing.md` already exists, read it and only complete the gaps.
2. Record the original request **without rewriting** in `docs/spec/00-briefing.md`.
3. Ask in blocks of up to 4 questions, with the recommendation as first option: problem, audience, objectives in order, deadline, constraints.
4. Write `docs/spec/01-objectives.md` using the `templates/objetives.md` template.
5. List open questions at the end of the file.
6. Move the card to the Spec column with `uv run Trama board move <card> Spec`.

Without human in session (server): do not ask — record the assumption marked as "Default — review" and proceed.