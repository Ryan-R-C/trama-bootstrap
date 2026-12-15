---
name: trama-rules
description: Writes the project's business rules in docs/rules, with examples and tests. Use when defining validations or domain restrictions.
argument-hint: "[rule-name]"
allowed-tools: Read Write Grep Glob Bash(uv run Trama *)
---

1. Create `docs/rules/<rule-name>.md` using the `templates/rules.md` template.
2. Specify the pattern, the exception and the expected test.
3. Record the test in `_trama_dev/tests/rules/` to validate.
4. Move the card to the Rules column with `uv run Trama board move <card> Rules`.

Without human in session (server): do not ask — record the assumption marked as "Default — review" and proceed.