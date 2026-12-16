"""Trama service layer — SOLID implementations of the protocols.

Applies SOLID principles via a service layer with the Singleton pattern
and Protocol interfaces (DIP):

- SRP: each service has a single responsibility
- OCP: behavior is extended through new protocol implementations
- LSP: protocol implementations are substitutable
- ISP: small, focused protocols
- DIP: modules depend on abstractions (Protocol), not implementations
- Singleton: a single instance manages each service's state
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Final

from trama.cli_helpers import load_plan_document
from trama.contracts.approval import Approval, EscopoTarefa
from trama.contracts.board import Board, Card
from trama.contracts.plan import Plan, Task
from trama.contracts.spec import RegraNegocio, Spec
from trama.protocols import (
    ApprovalRegistryProtocol,
    BoardManagerProtocol,
    PlanGenerator,
    SkeletonGenerator,
)

# ---------------------------------------------------------------------------
# Configuration constants (easily replaced via injection)
# ---------------------------------------------------------------------------

MAX_ARQUIVOS_POR_TAREFA: Final[int] = 5
CAMADAS: Final[list[str]] = [
    "model",
    "repository",
    "service",
    "controller",
    "view",
]

ARQUIVOS_POR_CAMADA: Final[dict[str, list[str]]] = {
    "model": ["app/models/{slug}.py", "tests/models/test_{slug}.py"],
    "repository": ["app/repositories/{slug}_repository.py"],
    "service": [
        "app/services/{slug}_service.py",
        "tests/services/test_{slug}_service.py",
    ],
    "controller": ["app/api/v1/{slug}.py", "tests/api/test_{slug}_api.py"],
    "view": ["app/templates/{slug}.html"],
}

# Roadmap table: requirement to leave each column (data, mirrors the spec)
TRANSITIONS: Final[dict[str, str]] = {
    "Ideias": "Briefing em docs/spec/00-briefing.md",
    "Spec": "Aprovação válida da spec (portão 1)",
    "Plano": "Aprovação válida do plano (portão 2)",
    "Aprovado": "Branch criada com o ID da tarefa no nome",
    "Fazendo": "`make check` verde e PR aberto",
    "Revisão": "PR mesclado (portão 3)",
}

APPROVALS_DIR: Final = Path(".trama") / "approvals"

# Bot/CI commit author patterns
BOT_AUTHOR_PATTERNS: Final[list[str]] = [
    r"trama[-_ ]?ci",
    r"github\[(actions|runner)\]",
    r"trama-ci@users\.noreply",
    r"actions-user",
    r"\[bot\]",
    r"noreply\.github\.com$",
]


class BoardError(ValueError):
    """Rejected transition: the message names the missing requirement."""


# ===========================================================================
# Plan Service — SRP: each class has a single responsibility
# ===========================================================================


class PlanNumberService:
    """Computes the next plan number from existing plans."""

    def next(self, plans_dir: Path) -> int:
        if not plans_dir.exists():
            return 1
        highest = 0
        for path in plans_dir.glob("*.md"):
            match = re.match(r"^(\d{1,3})-", path.name)
            if match:
                highest = max(highest, int(match.group(1)))
        return highest + 1


class TaskFactory:
    """Creates Task objects from business rules (SRP)."""

    def create(
        self,
        plan_num: int,
        index: int,
        rn: RegraNegocio,
        camada: str,
    ) -> Task:
        slug = self._slug(rn.id, rn.regra)
        arquivos = [a.format(slug=slug) for a in ARQUIVOS_POR_CAMADA[camada]][
            :MAX_ARQUIVOS_POR_TAREFA
        ]
        return Task(
            id=f"T-{plan_num:03d}-{index}",
            titulo=rn.regra,
            camada=camada,
            arquivos=arquivos,
            aceite=[rn.exemplo],
            testes=[rn.teste_esperado],
        )

    @staticmethod
    def _slug(rn_id: str, regra: str) -> str:
        words = re.sub(r"[^a-z0-9\s]", "", regra.lower()).split()[:4]
        slug = re.sub(r"[^a-z0-9]+", "-", "_".join(words)).strip("-")
        return slug or rn_id.lower()


class PlanBuilder:
    """Builds a Plan from an approved Spec (SRP).

    Coordinates: objective validation, numbering, task generation,
    spec hashing and Plan assembly.
    """

    def __init__(
        self,
        plan_number_service: PlanNumberService | None = None,
        task_factory: TaskFactory | None = None,
    ) -> None:
        self._plan_number = plan_number_service or PlanNumberService()
        self._task_factory = task_factory or TaskFactory()

    def build(self, spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
        if not spec.objetivos:
            raise ValueError("objetivos must contain at least one item")

        number = self._plan_number.next(plans_dir)
        spec_hash = self._sha256_documento(spec.model_dump_json())

        tasks: list[Task] = []
        for i, rn in enumerate(spec.regras, 1):
            camada = CAMADAS[min(i - 1, len(CAMADAS) - 1)]
            tasks.append(self._task_factory.create(number, i, rn, camada))

        return Plan(
            id=f"{number:03d}",
            titulo=titulo or spec.objetivos[0],
            spec_sha256=spec_hash,
            rn=[rn.id for rn in spec.regras],
            tarefas=tasks,
            riscos=[],
        )

    @staticmethod
    def _sha256_documento(text: str) -> str:
        normalized = "\n".join(line.rstrip() for line in text.splitlines())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class PlanService(PlanGenerator):
    """Concrete PlanGenerator implementation (Singleton).

    The __init__ guard prevents repeated calls from re-initializing state.
    """

    _instance: PlanService | None = None

    def __new__(cls):
        if cls._instance is None:
            instance: PlanService = super().__new__(cls)
            cls._instance = instance
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._builder = PlanBuilder()
        self._initialized = True

    def generate(self, spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
        return self._builder.build(spec, plans_dir, titulo)


def get_plan_service() -> PlanService:
    """Returns the shared PlanService instance."""
    return PlanService()


# ===========================================================================
# Board Service — Singleton for Kanban board management
# ===========================================================================


class BoardManager(BoardManagerProtocol):
    """Kanban board manager implemented as a Singleton.

    SRP: single responsibility over board operations (init, load, save,
    create_card, move_card).
    OCP: the transition table is configurable via the constructor.
    """

    _instance: BoardManager | None = None
    _initialized: bool = False

    def __new__(cls, transitions: dict[str, str] | None = None):
        if cls._instance is None:
            instance: BoardManager = super().__new__(cls)
            cls._instance = instance
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, transitions: dict[str, str] | None = None) -> None:
        if self._initialized:
            return
        self._transitions = transitions or dict(TRANSITIONS)
        self._initialized = True

    # --- BoardManagerProtocol implementation -------------------------------

    def init_board(self, path: Path) -> Board:
        if path.exists():
            return self.load_board(path)

        now = self._now()
        board = Board(
            cartoes=[
                Card(
                    id="T-000-1",
                    titulo="Boas-vindas — apague este cartão",
                    coluna="Ideias",
                    plano="docs/plans/000-boas-vindas.md",
                    atualizado_em=now,
                )
            ]
        )
        self.save_board(path, board)
        return board

    def load_board(self, path: Path) -> Board:
        return Board.model_validate_json(path.read_text(encoding="utf-8"))

    def save_board(self, path: Path, board: Board) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(board.model_dump_json(indent=2) + "\n", encoding="utf-8")

    def create_card(
        self,
        path: Path,
        titulo: str,
        plano: str,
        rn: list[str] | None = None,
        branch: str = "",
    ) -> Card:
        board = self.load_board(path)
        card_id = self._next_card_id(board, plano)
        card = Card(
            id=card_id,
            titulo=titulo,
            coluna="Ideias",
            plano=plano,
            rn=rn or [],
            branch=branch,
            atualizado_em=self._now(),
        )
        board.cartoes.append(card)
        self.save_board(path, board)
        return card

    def move_card(self, path: Path, card_id: str, para: str) -> Card:
        board = self.load_board(path)
        card = next((c for c in board.cartoes if c.id == card_id), None)
        if card is None:
            raise BoardError(f"cartão {card_id} não encontrado no quadro {path}")
        if para not in board.colunas:
            raise BoardError(
                f"coluna '{para}' não existe; colunas válidas: "
                f"{', '.join(board.colunas)}"
            )
        origem = card.coluna
        idx = board.colunas.index(origem)
        if idx + 1 >= len(board.colunas) or board.colunas[idx + 1] != para:
            requirement = self._transitions.get(origem, "transição não permitida")
            nxt = board.colunas[idx + 1] if idx + 1 < len(board.colunas) else "-"
            raise BoardError(
                f"transição {origem} → {para} recusada: falta {requirement}; "
                f"mova para '{nxt}' primeiro"
            )
        card.coluna = para
        card.atualizado_em = self._now()
        self.save_board(path, board)
        return card

    # --- Helpers -----------------------------------------------------------

    @staticmethod
    def _now() -> str:
        return _dt.datetime.now(_dt.UTC).astimezone().isoformat(timespec="seconds")

    @staticmethod
    def _next_card_id(board: Board, plano: str) -> str:
        match = re.search(r"(\d{3})", Path(plano).stem)
        prefix = f"T-{match.group(1)}" if match else "T-000"
        n = 0
        for card in board.cartoes:
            if card.id.startswith(prefix):
                tail = card.id.rsplit("-", 1)[-1]
                if tail.isdigit():
                    n = max(n, int(tail))
        return f"{prefix}-{n + 1}"


def get_board_manager() -> BoardManager:
    """Returns the BoardManager Singleton instance."""
    return BoardManager()


# ===========================================================================
# Approval Service — Singleton for approval records
# ===========================================================================


class ApprovalRegistry(ApprovalRegistryProtocol):
    """Approval registry implemented as a Singleton.

    SRP: single responsibility over creating, loading and verifying
    approvals.
    """

    _instance: ApprovalRegistry | None = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            instance: ApprovalRegistry = super().__new__(cls)
            cls._instance = instance
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True

    # --- ApprovalRegistryProtocol implementation ----------------------------

    def record_approval(
        self,
        root: Path,
        tipo: str,
        documento: str,
        aprovado_por: str,
        origem: str,
        observacoes: str = "",
        em: str = "",
    ) -> Path:
        doc_path = root / documento
        now = em or _dt.datetime.now(_dt.UTC).astimezone().isoformat(timespec="seconds")

        task_id = ""
        escopo_tarefas: list[EscopoTarefa] = []
        if tipo == "plano" and doc_path.exists():
            plan = load_plan_document(doc_path)
            for task in plan.get("tarefas", []) or []:
                if isinstance(task, dict):
                    escopo_tarefas.append(
                        EscopoTarefa(
                            id=str(task.get("id", "")),
                            arquivos=list(task.get("arquivos", []) or []),
                        )
                    )
            if escopo_tarefas:
                task_id = escopo_tarefas[0].id

        approval = Approval(
            versao=1,
            tipo=tipo,
            documento=documento,
            sha256=self.compute_document_hash(doc_path),
            aprovado_por=aprovado_por,
            em=now,
            origem=origem,
            observacoes=observacoes,
            tarefa=task_id,
            escopo_tarefas=escopo_tarefas,
        )
        path = self._approval_path(root, tipo, documento, approval.em)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(approval.model_dump_json(indent=2) + "\n", encoding="utf-8")
        return path

    def latest_valid_approval(
        self, root: Path, tipo: str, doc_path: Path
    ) -> dict | None:
        approvals_dir = root / APPROVALS_DIR
        if not approvals_dir.exists():
            return None
        document_rel = doc_path.relative_to(root).as_posix()
        candidates: list[tuple[str, dict, Path]] = []
        for file in approvals_dir.glob(f"{tipo}-*.json"):
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if data.get("tipo") != tipo or data.get("documento") != document_rel:
                continue
            candidates.append((data.get("em", ""), data, file))
        candidates.sort(key=lambda item: item[0], reverse=True)
        for _em, data, _file in candidates:
            if data.get("sha256") == self.compute_document_hash(doc_path):
                return data
        return None

    def verify_approvals(self, root: Path) -> list[str]:
        problems: list[str] = []
        approvals_dir = root / APPROVALS_DIR
        if not approvals_dir.exists():
            return problems
        for file in sorted(approvals_dir.glob("*.json")):
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
                Approval(**data)
            except (OSError, ValueError) as e:
                problems.append(f"{file.name}: arquivo inválido ({e})")
                continue
            doc_path = root / data.get("documento", "")
            if not doc_path.exists():
                problems.append(
                    f"{file.name}: documento ausente: {data.get('documento')}"
                )
                continue
            if self.compute_document_hash(doc_path) != data.get("sha256"):
                problems.append(
                    f"{file.name}: hash não bate com {data.get('documento')} "
                    "(documento mudou depois da aprovação)"
                )
            author = self._last_commit_author(root, file.relative_to(root))
            if author and self._is_bot_author(*author):
                name, email = author
                problems.append(
                    f"{file.name}: criada por commit de bot ({name} <{email}>); "
                    "aprovação precisa ser gravada por humano"
                )
        return problems

    def compute_document_hash(self, doc_path: Path) -> str:
        raw = doc_path.read_bytes().decode("utf-8")
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        normalized = "\n".join(line.rstrip() for line in raw.splitlines())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    # --- Helpers ------------------------------------------------------------

    def _approval_path(self, root: Path, tipo: str, documento: str, em: str) -> Path:
        day = em[:10]
        stem = Path(documento).stem
        slug = re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-") or "doc"
        return root / APPROVALS_DIR / f"{tipo}-{slug}-{day}.json"

    def _git_config_approver(self, root: Path) -> str:
        override = os.environ.get("TRAMA_APPROVED_BY", "").strip()
        if override:
            return override
        name = email = ""
        for key, var in (("user.name", "name"), ("user.email", "email")):
            try:
                result = subprocess.run(
                    ["git", "-C", str(root), "config", "--get", key],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
            except (subprocess.SubprocessError, OSError):
                continue
            value = result.stdout.strip()
            if var == "name":
                name = value
            else:
                email = value
        if name and email:
            return f"{name} <{email}>"
        if name:
            return name
        if email:
            return email
        return ""

    def _is_bot_author(self, name: str, email: str) -> bool:
        who = f"{name} {email}".lower()
        return any(re.search(p, who, re.IGNORECASE) for p in BOT_AUTHOR_PATTERNS)

    def _last_commit_author(self, root: Path, file_rel: Path) -> tuple[str, str] | None:
        try:
            result = subprocess.run(
                [
                    "git",
                    "-C",
                    str(root),
                    "log",
                    "-1",
                    "--format=%an%x09%ae",
                    "--",
                    str(file_rel),
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            )
        except (subprocess.SubprocessError, OSError):
            return None
        line = result.stdout.strip()
        if not line:
            return None
        name, _, email = line.partition("\t")
        return name, email


def get_approval_registry() -> ApprovalRegistry:
    """Returns the ApprovalRegistry Singleton instance."""
    return ApprovalRegistry()


# ===========================================================================
# Skeleton Service — FastAPI-MVC skeleton generation (Singleton)
# ===========================================================================


class SkeletonService(SkeletonGenerator):
    """Generates the FastAPI-MVC skeleton file dictionary (Singleton)."""

    _instance: SkeletonService | None = None

    def __new__(cls):
        if cls._instance is None:
            instance: SkeletonService = super().__new__(cls)
            cls._instance = instance
        return cls._instance

    def generate(self, spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
        pkg_name = project_name.lower().replace(" ", "_")
        files: dict[str, str] = {}

        files[f"src/{pkg_name}/main.py"] = (
            "from fastapi import FastAPI\n\n"
            f'app = FastAPI(title="{project_name}")\n\n'
            '@app.get("/")\n'
            "def read_root():\n"
            f'    return {{"message": "Bem-vindo ao {project_name}"}}\n'
        )

        files["pyproject.toml"] = (
            "[project]\n"
            f'name = "{pkg_name}"\n'
            'version = "0.1.0"\n'
            'description = "Gerado por Trama"\n'
            "dependencies = [\n"
            '    "fastapi>=0.100.0",\n'
            '    "uvicorn>=0.20.0",\n'
            '    "pydantic>=2.0.0"\n'
            "]\n"
        )

        return files


def get_skeleton_service() -> SkeletonService:
    """Returns the SkeletonService Singleton instance."""
    return SkeletonService()
