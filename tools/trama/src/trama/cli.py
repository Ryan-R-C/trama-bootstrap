"""CLI for Trama tools — refactored to use service layer (SOLID).

Dependencies: depends on abstractions (Protocol), not concrete implementations.
All imports live at module top (E402-free); commands stay thin (SRP) and
delegate every rule to the services in ``trama.services``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
import yaml
from pydantic import ValidationError

from trama.approvals import (
    APPROVALS_DIR,
    _git_config_approver,
    compute_document_hash,
    record_approval,
    verify_approvals,
)
from trama.board import (
    BoardError,
    create_card,
    init_board,
    load_board,
    move_card,
)
from trama.contracts.approval import Approval
from trama.contracts.board import Board
from trama.contracts.plan import Plan
from trama.contracts.spec import Spec
from trama.plans import create_plan, write_plan_file
from trama.protocols import (
    BoardManagerProtocol,
    PlanGenerator,
    SkeletonGenerator,
)
from trama.services import (
    get_board_manager,
    get_plan_service,
    get_skeleton_service,
)
from trama.skills.trama_entrevista import extract_spec_from_briefing

# OCP: CONTRACTS registry is easily extensible via new contract types
CONTRACTS = {
    "approval": Approval,
    "board": Board,
    "plan": Plan,
    "spec": Spec,
}


def _validate_doc(doc_type: str, file_path: Path) -> None:
    """Validate a document against its contract schema."""
    try:
        text = file_path.read_text(encoding="utf-8")
        if file_path.suffix in [".yaml", ".yml"]:
            data = yaml.safe_load(text)
        elif text.lstrip().startswith("---"):
            # Markdown plan: the contract lives in the YAML frontmatter (T-06).
            fm = text.split("---", 2)[1]
            data = yaml.safe_load(fm)
        else:
            data = json.loads(text)

        CONTRACTS[doc_type](**data)
        click.echo(f"✅ {file_path} is valid {doc_type}.")
    except ValidationError as e:
        click.echo(f"❌ {file_path} invalid {doc_type}: {e}", err=True)
        sys.exit(1)
    except Exception as e:  # noqa: BLE001
        click.echo(
            f"❌ An unexpected error occurred while validating {file_path}: {e}",
            err=True,
        )
        sys.exit(1)


@click.group()
def main():
    """Trama CLI tools."""


@main.command()
@click.argument("doc_type", type=click.Choice(list(CONTRACTS.keys())))
@click.argument("file_path", type=click.Path(exists=True))
def validate(doc_type, file_path):
    """Validate a Spec, Approval, Board or Plan document."""
    _validate_doc(doc_type, Path(file_path))


@main.command("gen-schemas")
def gen_schemas_cmd():
    """Regenerate the JSON Schemas of contracts in src/trama/schemas/."""
    from trama.schemas_gen import generate_schemas

    for path in generate_schemas():
        click.echo(f"✅ schema written: {path}")


# --- T-11: plano ---------------------------------------------------------


@main.group("plan")
def plan_cmd():
    """Planos de tarefas (docs/plans/)."""


@plan_cmd.command("new")
@click.option(
    "--spec",
    "spec_path",
    required=True,
    type=click.Path(exists=True),
    help="Spec aprovado (JSON) a partir do qual gerar o plano",
)
@click.option("--title", "titulo", default="", help="Título do plano")
@click.option(
    "--plans-dir",
    default="docs/plans",
    type=click.Path(),
    help="Diretório dos planos",
)
def plan_new(spec_path, titulo, plans_dir):
    """Gerar um plano válido a partir de um spec aprovado (T-11)."""
    spec = Spec.model_validate_json(Path(spec_path).read_text(encoding="utf-8"))
    plans = Path(plans_dir)
    plan = create_plan(spec, plans_dir=plans, titulo=titulo)
    path = write_plan_file(plan, plans_dir=plans)
    click.echo(f"✅ plano criado: {path}")
    click.echo(f"   {len(plan.tarefas)} tarefas, RN: {', '.join(plan.rn)}")


# --- T-12: aprovações ----------------------------------------------------


@main.group("approvals")
def approvals_cmd():
    """Estado das aprovações (fonte do que as skills injetam via `!`)."""


@approvals_cmd.command("status")
@click.argument("tipo", type=click.Choice(["spec", "plano", "pr"]))
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Raiz do repositório",
)
def approvals_status(tipo, root_path):
    """Estado da aprovação mais recente de TIPO: válida, inválida ou nenhuma."""
    root = Path(root_path)
    approvals_dir = root / APPROVALS_DIR
    if not approvals_dir.exists():
        click.echo("nenhuma aprovação registrada")
        return
    candidates: list[tuple[str, dict]] = []
    for file in approvals_dir.glob(f"{tipo}-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("tipo") == tipo:
            candidates.append((data.get("em", ""), data))
    if not candidates:
        click.echo("nenhuma aprovação registrada")
        return
    candidates.sort(key=lambda item: item[0], reverse=True)
    _em, data = candidates[0]
    doc_path = root / data.get("documento", "")
    if doc_path.exists() and compute_document_hash(doc_path) == data.get("sha256"):
        click.echo(
            f"válida — {data.get('documento')} aprovado por {data.get('aprovado_por')}"
        )
    else:
        click.echo(f"inválida — {data.get('documento')} mudou depois da aprovação")


@main.command("approve")
@click.argument("tipo", type=click.Choice(["spec", "plano", "pr"]))
@click.argument("documento", type=click.Path(exists=True))
@click.option(
    "--by",
    "aprovado_por",
    default="",
    help="Nome e e-mail do aprovador (padrão: git config)",
)
@click.option(
    "--origin",
    "origem",
    default="local",
    type=click.Choice(["local", "github-label", "runner"]),
    help="Origem da aprovação",
)
@click.option("--note", "observacoes", default="", help="Observações")
def approve_cmd(tipo, documento, aprovado_por, origem, observacoes):
    """Registrar uma aprovação humana (T-12, RN-503)."""
    doc_path = Path(documento).resolve()
    root = Path.cwd()
    try:
        rel = doc_path.relative_to(root).as_posix()
    except ValueError:
        rel = doc_path.as_posix()
    aprovado_por = aprovado_por or _git_config_approver(root)
    if not aprovado_por:
        click.echo(
            "❌ aprovador desconhecido: passe --by ou configure git user.name/user.email",
            err=True,
        )
        sys.exit(1)
    path = record_approval(
        root=root,
        tipo=tipo,
        documento=rel,
        aprovado_por=aprovado_por,
        origem=origem,
        observacoes=observacoes,
    )
    click.echo(f"✅ aprovação registrada: {path}")


@main.command("verify-approvals")
@click.option(
    "--root",
    "root_path",
    default=".",
    type=click.Path(exists=True),
    help="Raiz do repositório",
)
def verify_approvals_cmd(root_path):
    """Conferir aprovações: hash bate e autor do commit não é bot (T-12)."""
    problems = verify_approvals(Path(root_path))
    if problems:
        for problem in problems:
            click.echo(f"❌ {problem}", err=True)
        sys.exit(1)
    click.echo("✅ todas as aprovações válidas")


# --- T-13: quadro --------------------------------------------------------


@main.group("board")
def board_cmd():
    """Quadro Kanban (.trama/board.json) — só se move por aqui (T-13)."""


@board_cmd.command("init")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(),
    help="Caminho do quadro",
)
def board_init(board_path):
    """Criar o quadro inicial com as 7 colunas."""
    path = Path(board_path)
    init_board(path)
    click.echo(f"✅ quadro inicializado: {path}")


@board_cmd.command("show")
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_show(board_path):
    """Mostrar o quadro por coluna."""
    board = load_board(Path(board_path))
    for col in board.colunas:
        cards = [c for c in board.cartoes if c.coluna == col]
        click.echo(f"\n{col} ({len(cards)})")
        for card in cards:
            click.echo(f"  [{card.id}] {card.titulo}")


@board_cmd.command("move")
@click.argument("card_id")
@click.argument("para")
@click.option(
    "--path",
    "board_path",
    default=".trama/board.json",
    type=click.Path(exists=True),
)
def board_move(card_id, para, board_path):
    """Mover um cartão um passo para a frente (confere a tabela)."""
    try:
        card = move_card(Path(board_path), card_id, para)
    except BoardError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)
    click.echo(f"✅ {card.id} → {card.coluna}")


@board_cmd.command("add")
@click.option("--title", "titulo", required=True, help="Título do cartão")
@click.option(
    "--plan",
    "plano",
    required=True,
    type=click.Path(exists=True),
    help="Caminho do plano",
)
@click.option(
    "--path", "board_path", default=".trama/board.json", type=click.Path(exists=True)
)
def board_add(titulo, plano, board_path):
    """Criar um cartão (um por tarefa ao montar o plano)."""
    card = create_card(Path(board_path), titulo=titulo, plano=plano)
    click.echo(f"✅ cartão criado: {card.id} (Ideias) — {card.titulo}")


# --- T-14: init orchestration (DIP via protocols) ------------------------


class InitService:
    """Orchestrates the ``trama init`` flow (T-14) with dependency injection.

    Coordinates: spec extraction → validation → plan generation →
    skeleton generation → board initialization. Each step is delegated to
    an abstraction (Protocol) implemented by the service layer (SRP + DIP).
    The ``trama.services`` Singletons are used by default.
    """

    def __init__(
        self,
        spec_extractor=None,
        plan_generator: PlanGenerator | None = None,
        skeleton_generator: SkeletonGenerator | None = None,
        board_manager: BoardManagerProtocol | None = None,
    ):
        """Initialize with injected dependencies (DIP compliance)."""
        self._extract_spec = spec_extractor or extract_spec_from_briefing
        self._plan_generator = plan_generator or get_plan_service()
        self._skeleton_generator = skeleton_generator or get_skeleton_service()
        self._board_manager = board_manager or get_board_manager()

    def run(
        self, briefing: Path, project_name: str, dest: Path
    ) -> tuple[Spec, Plan, Board]:
        """Execute the full initialization flow.

        Returns:
            Tuple of (spec, plan, board) for verification.
        """
        # Step 1: Extract spec from briefing
        click.echo("📝 Step 1/5: Extraindo especificação do briefing...")
        spec = self._extract_spec(briefing, project_name)
        click.echo(f"  ✅ Spec gerada com {len(spec.regras)} regras")

        # Step 2: Validate spec
        click.echo("✅ Step 2/5: Validando especificação...")
        try:
            CONTRACTS["spec"](**spec.model_dump())
            click.echo("  ✅ Spec válida")
        except ValidationError as e:
            click.echo(f"❌ Spec inválida: {e}", err=True)
            raise click.Abort()

        # Step 3: Generate plan (PlanGenerator protocol → markdown T-06)
        click.echo("📋 Step 3/5: Gerando plano de implementação...")
        plans_dir = dest / "docs" / "plans"
        plan = self._plan_generator.generate(spec, plans_dir, project_name)
        plan_path = write_plan_file(plan, plans_dir)
        click.echo(f"  ✅ Plano salvo em: {plan_path}")

        # Step 4: Generate skeleton — one file per entry of the generated dict
        click.echo("🏗️  Step 4/5: Gerando esqueleto FastAPI-MVC...")
        files = self._skeleton_generator.generate(spec, project_name)
        for rel_path, content in files.items():
            file_path = dest / rel_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")
        click.echo(f"  ✅ {len(files)} arquivos gerados em {dest}")

        # Step 5: Initialize board (BoardManagerProtocol → .trama/board.json)
        click.echo("📊 Step 5/5: Inicializando quadro Kanban...")
        board_path = dest / ".trama" / "board.json"
        board = self._board_manager.init_board(board_path)
        click.echo(f"  ✅ Quadro salvo em: {board_path}")

        return spec, plan, board


@main.command()
@click.option("--briefing", required=True, help="Path to briefing markdown file")
@click.option("--name", default="MinhaAplicacao", help="Nome do projeto")
@click.option("--dest", default="src/minha_app", help="Diretorio de saida")
def init(briefing, name, dest):
    """Gerar o esqueleto completo do projeto a partir de um briefing.

    Flow:
    1. Validar briefing
    2. Gerar spec a partir do briefing
    3. Gerar plano a partir do spec
    4. Gerar skeleton fastapi-mvc
    5. Criar estrutura de quadros kanban
    """
    briefing_path = Path(briefing).resolve()
    dest_path = Path(dest)

    service = InitService()
    _spec, _plan, _board = service.run(briefing_path, name, dest_path)

    click.echo("\n🎉 Init completo! Seu projeto está pronto.")
    click.echo("\nPróximos passos:")
    click.echo(f"  $ cd {dest}")
    click.echo("  $ uv sync")
    click.echo("  $ make check")
    click.echo(f"  $ uv run {name}.main")


if __name__ == "__main__":
    main()
