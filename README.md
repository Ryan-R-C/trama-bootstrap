# Trama Bootstrap

Trama is an open-source base repository of agent skills, subagents, hooks and text templates that takes a conversation or a task description to an approved pull request. Nothing becomes code before three recorded human approvals: the spec, the plan and the pull request.

## Hermes Project Configuration

This project is configured in the Hermes desktop app with:

- **Profile:** `trama` (located at `~/.hermes/profiles/trama/`)
- **Project:** `trama-bootstrap` (primary folder: `tools/trama/`)
- **Skills:** 6 Trama skills installed (`trama_aprovar`, `trama_plano`, `trama_quadro`, `trama_entrevista`, `trama_arquitetura`, `trama_regras`)
- **Folders:** `tools/trama/` (primary) and `trama/` (original)

### Skills

| Skill | Description |
|-------|-------------|
| `trama-aprovar` | Records human approval of a spec, plan, or PR (RN-503) |
| `trama-plano` | Transforms approved spec into task plan (T-11) |
| `trama-quadro` | Kanban board management (T-13) |
| `trama-entrevista` | Extracts structured spec from markdown briefing |
| `trama-arquitetura` | Generates project skeleton structure |
| `trama-regras` | Business rules extraction and validation |

## SOLID Principles Applied

The codebase applies SOLID principles with a **Singleton Service Layer**:

| Principle | Implementation |
|-----------|----------------|
| SRP | Each service (PlanService, BoardManager, ApprovalRegistry) has a single responsibility |
| OCP | Tables of transitions/configurations are injectable |
| LSP | Interfaces implementable by multiple data sources |
| ISP | Small, focused interfaces (IPlanService, IBoardManager, IApprovalRegistry) |
| DIP | Domain depends on abstractions (Protocols), not implementations |
| Singleton | Single instance manages state per service |

## Two ways to start

- **New product:** create a repository from this template, then run `/trama-init`.
- **Existing project without AI:** run `trama adopt <repository>`.

Each product gets two public repositories: the scaffold, which holds the process (specs, plans, decisions, approvals, board, reviews), and the app, which holds the code and lives in the scaffold's `app/` folder with its own git.

Always open your coding agent at the root of the scaffold: project hooks load from the folder where the session starts.

## Inspiration

Trama was inspired by Urdume and by Curso em Vídeo. No text, skill or file from Urdume is reused here.

## License

[MIT](LICENSE)