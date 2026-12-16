"""Trama protocols (interfaces) — DIP: modules depend on abstractions.

ISP: one small, focused protocol per service.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from trama.contracts.board import Board, Card
from trama.contracts.plan import Plan
from trama.contracts.spec import Spec


class PlanGenerator(Protocol):
    """Generates a Plan from an approved Spec."""

    def generate(self, spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
        """Builds the plan for the next available number."""
        ...


class SkeletonGenerator(Protocol):
    """Generates the project skeleton file dictionary."""

    def generate(self, spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
        """Returns {file_path: content}."""
        ...


class BoardManagerProtocol(Protocol):
    """Kanban board operations."""

    def init_board(self, path: Path) -> Board:
        """Creates the initial board at path (or loads the existing one)."""
        ...

    def load_board(self, path: Path) -> Board:
        """Reads the board from path."""
        ...

    def save_board(self, path: Path, board: Board) -> None:
        """Writes the board to path."""
        ...

    def create_card(
        self,
        path: Path,
        titulo: str,
        plano: str,
        rn: list[str] | None = None,
        branch: str = "",
    ) -> Card:
        """Creates a card in the Ideas column with the next free id."""
        ...

    def move_card(self, path: Path, card_id: str, para: str) -> Card:
        """Moves card card_id to column `para` if allowed."""
        ...


class ApprovalRegistryProtocol(Protocol):
    """Human approval records (spec, plan, PR)."""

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
        """Stores the approval as JSON under .trama/approvals/."""
        ...

    def latest_valid_approval(
        self, root: Path, tipo: str, doc_path: Path
    ) -> dict | None:
        """Most recent valid approval (hash matches) or None."""
        ...

    def verify_approvals(self, root: Path) -> list[str]:
        """Lists problems in .trama/approvals/ (hash, bot, document)."""
        ...

    def compute_document_hash(self, doc_path: Path) -> str:
        """SHA-256 of the normalized document (CRLF and trailing spaces ignored)."""
        ...
