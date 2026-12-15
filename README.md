# Trama Bootstrap

A project scaffold for the Trama Bootstrap process.

## Structure

This repository holds the **process** of a product, not its code. The product's actual code lives in a separate repository in the `app/` folder with its own git.

## The Trama Process

1. **interview** - Record the briefing and objectives
2. **rules** - Define business rules with tests  
3. **architecture** - Document technology stack and ADRs
4. **Gate 1** - Human approves the spec
5. **plan** - Split work into tasks
6. **Gate 2** - Human approves the plan
7. **implement** - Write code (tests first)
8. **review** - Architecture and security review
9. **publish** - Open pull request
10. **Gate 3** - Human merges

## Commands

```bash
uv sync --project tools/trama    # Install the trama CLI
```

## Starting a New Feature

Run `trama interview` and provide your project description to begin.

## Documentation

- `AGENTS.md` - Agent rules and workflow
- `CLAUDE.md` - Agent instructions and folder map
- `.trama/templates/` - Templates for briefing, objectives, plan, ADR, PR
- `.agents/skills/` - Skills (trama-interview, trama-rules, trama-architecture, trama-plan, trama-board, trama-approve)
- `.trama/hooks/` - Scope guard, secrets guard, formatter, final check
- `.trama/templates/` - Text templates

## Standards

- Conventional Commits
- Tests first (TDD)
- Three human approvals required
- Files are the memory (no chat history)
- Scope enforced via plan approvals