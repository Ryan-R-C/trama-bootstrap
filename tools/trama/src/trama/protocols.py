"""Protocolos e interfaces para injeção de dependência (DIP — SOLID).

Define os contratos abstratos que os serviços concretos devem cumprir,
permitindo que a CLI e as skills dependam de abstrações, não de implementações.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from trama.contracts.board import Board
from trama.contracts.plan import Plan
from trama.contracts.spec import Spec


@runtime_checkable
class PlanGenerator(Protocol):
    """Interface para geração de planos a partir de specs aprovadas."""

    def generate(self, spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
        """Gera um Plan válido a partir de um Spec aprovado."""
        ...


@runtime_checkable
class BoardManager(Protocol):
    """Interface para gerenciamento do quadro Kanban (Singleton)."""

    def init_board(self, path: Path) -> Board:
        """Cria ou carrega o quadro inicial em ``path``."""
        ...

    def load_board(self, path: Path) -> Board:
        """Carrega o quadro de ``path``."""
        ...

    def save_board(self, path: Path, board: Board) -> None:
        """Persiste o quadro em ``path``."""
        ...

    def create_card(
        self,
        path: Path,
        titulo: str,
        plano: str,
        rn: list[str] | None = None,
        branch: str = "",
    ):
        """Cria um cartão em Ideias."""
        ...

    def move_card(self, path: Path, card_id: str, para: str):
        """Move um cartão um passo para a frente."""
        ...


@runtime_checkable
class ApprovalRegistry(Protocol):
    """Interface para registro e verificação de aprovações (Singleton)."""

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
        """Grava uma nova aprovação com hash do documento atual."""
        ...

    def latest_valid_approval(
        self, root: Path, tipo: str, doc_path: Path
    ) -> dict | None:
        """Devolve a aprovação mais recente válida para o documento."""
        ...

    def verify_approvals(self, root: Path) -> list[str]:
        """Conferência de CI: devolve lista de problemas (vazia = verde)."""
        ...

    def compute_document_hash(self, doc_path: Path) -> str:
        """SHA-256 normalizado do documento."""
        ...


@runtime_checkable
class SkeletonGenerator(Protocol):
    """Interface para geração de esqueleto de projeto (FastAPI-MVC)."""

    def generate(self, spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
        """Devolve um dicionário {caminho: conteúdo} de arquivos."""
        ...
