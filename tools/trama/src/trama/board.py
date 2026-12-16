"""T-13: Kanban board (.trama/board.json).

A card only moves through the ``trama board move`` command, which checks
the transition against the roadmap table: one step at a time, forward,
naming the missing requirement.

Refactored to delegate to the service layer (BoardManager Singleton),
keeping the existing public API for compatibility with tests.
Applies SOLID principles:
- SRP: BoardManager isolates board operations
- OCP: transition table configurable via injection
- DIP: depends on abstractions (Protocol), not implementations
- Singleton: a single instance manages the board state
"""

from __future__ import annotations

from pathlib import Path

from trama.contracts.board import Board, Card
from trama.services import TRANSITIONS, BoardError, get_board_manager

__all__ = [
    "TRANSITIONS",
    "BoardError",
    "create_card",
    "init_board",
    "load_board",
    "move_card",
    "save_board",
    "transition_requirements",
]


def load_board(path: Path) -> Board:
    """Load the board from the given path."""
    return get_board_manager().load_board(path)


def save_board(path: Path, board: Board) -> None:
    """Save the board to the given path."""
    get_board_manager().save_board(path, board)


def init_board(path: Path) -> Board:
    """Create the initial board (if missing) with the 7 columns."""
    return get_board_manager().init_board(path)


def create_card(
    path: Path,
    titulo: str,
    plano: str,
    rn: list[str] | None = None,
    branch: str = "",
) -> Card:
    """Create a card in Ideas (one per task when assembling the plan)."""
    return get_board_manager().create_card(
        path=path, titulo=titulo, plano=plano, rn=rn, branch=branch
    )


def move_card(path: Path, card_id: str, para: str) -> Card:
    """Move the card one step forward, or refuse naming the requirement."""
    return get_board_manager().move_card(path, card_id, para)


def transition_requirements() -> dict[str, str]:
    """Requirement to leave each column (roadmap table)."""
    return dict(TRANSITIONS)
