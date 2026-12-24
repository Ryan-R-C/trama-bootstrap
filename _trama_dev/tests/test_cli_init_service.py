"""T-14: InitService — orchestration of the ``trama init`` flow.

The service depends on abstractions (Protocol). With injected fakes, the
full flow must produce: spec, plan file, skeleton files and board file.

Regression: InitService used to import skill functions that do not exist
(``generate_plan``) and called ``init_board`` with swapped arguments
(project name in place of the path).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from trama.cli import InitService
from trama.contracts.board import Board
from trama.contracts.plan import Plan, Task
from trama.contracts.spec import RegraNegocio, Spec


def _spec() -> Spec:
    return Spec(
        briefing="Task app with list and persistence",
        objetivos=["Task app"],
        regras=[
            RegraNegocio(
                id="RN-001",
                regra="Task title is required",
                exemplo="POST /tarefas sem título retorna 422",
                teste_esperado="test_rn001_rejects_task_without_title",
                origem="entrevista",
            )
        ],
    )


def _plan() -> Plan:
    return Plan(
        id="001",
        titulo="Task app",
        spec_sha256="a" * 64,
        rn=["RN-001"],
        tarefas=[
            Task(
                id="T-001-1",
                titulo="Task title is required",
                camada="model",
                arquivos=["app/models/tarefa.py"],
            )
        ],
    )


class FakePlanGenerator:
    def generate(self, spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
        return _plan()


class FakeSkeletonGenerator:
    def generate(self, spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
        return {"src/app/main.py": "app = 1\n"}


class FakeBoardManager:
    """Fake that mirrors the real contract: records the path and writes the file.

    Implements the full BoardManagerProtocol so it is structurally
    compatible (mypy); only ``init_board`` carries test behavior — the
    other operations just record their calls.
    """

    def __init__(self) -> None:
        self.saved: list[Path] = []
        self.created: list[str] = []
        self.moved: list[tuple[str, str]] = []

    def init_board(self, path: Path) -> Board:
        self.saved.append(path)
        board = Board.model_validate(
            {
                "cartoes": [
                    {
                        "id": "T-000-1",
                        "titulo": "Boas-vindas — apague este cartão",
                        "coluna": "Ideias",
                        "plano": "docs/plans/000-boas-vindas.md",
                        "atualizado_em": "2026-12-16T12:00:00-03:00",
                    }
                ]
            }
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(board.model_dump_json(indent=2), encoding="utf-8")
        return board

    def load_board(self, path: Path) -> Board:
        return Board.model_validate_json(path.read_text(encoding="utf-8"))

    def save_board(self, path: Path, board: Board) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(board.model_dump_json(indent=2), encoding="utf-8")

    def create_card(
        self,
        path: Path,
        titulo: str,
        plano: str,
        rn: list[str] | None = None,
        branch: str = "",
    ) -> Any:
        self.created.append(titulo)
        raise NotImplementedError("create_card is not part of the init flow test")

    def move_card(self, path: Path, card_id: str, para: str) -> Any:
        self.moved.append((card_id, para))
        raise NotImplementedError("move_card is not part of the init flow test")


def test_init_service_full_flow_writes_plan_skeleton_and_board(tmp_path: Path) -> None:
    briefing = tmp_path / "briefing.md"
    briefing.write_text("# Briefing\n", encoding="utf-8")
    dest = tmp_path / "out"

    service = InitService(
        spec_extractor=lambda b, name: _spec(),
        plan_generator=FakePlanGenerator(),
        skeleton_generator=FakeSkeletonGenerator(),
        board_manager=FakeBoardManager(),
    )

    spec, plan, board = service.run(briefing, "MinhaAplicacao", dest)

    assert spec.objetivos == ["Task app"]
    assert plan.id == "001"
    assert board.cartoes[0].id == "T-000-1"
    # Plan written as Markdown with frontmatter (T-06 format)
    assert (dest / "docs" / "plans" / "001-task-app.md").exists()
    # Skeleton: one file per entry of the generated dict
    assert (dest / "src" / "app" / "main.py").exists()
    # Board initialized at the default .trama/board.json path
    assert (dest / ".trama" / "board.json").exists()


def test_init_service_defaults_to_service_layer_singletons() -> None:
    from trama.services import (
        get_board_manager,
        get_plan_service,
        get_skeleton_service,
    )

    service = InitService()

    assert service._plan_generator is get_plan_service()
    assert service._skeleton_generator is get_skeleton_service()
    assert service._board_manager is get_board_manager()
