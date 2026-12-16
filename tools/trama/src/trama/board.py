"""T-13: quadro Kanban (.trama/board.json).

O cartão só se move pelo comando ``trama board move``, que confere a
transição contra a tabela do roadmap: um passo por vez, para frente,
nomeando a exigência que falta.

Refatorado para delegar para a camada de serviços (BoardManager Singleton),
mantendo a API pública existente para compatibilidade com testes.
Aplica os princípios SOLID:
- SRP: BoardManager separa as operações do board
- OCP: tabela de transições configurável via injção
- DIP: depende de abstrações (Protocol), não de implementações
- Singleton: única instância gerencia o estado
"""

from __future__ import annotations

from pathlib import Path

from trama.contracts.board import Board, Card

# Exporta BoardError para compatibilidade
from trama.services import BoardError, get_board_manager

# Tabela de transições (ordem das colunas = ordem do fluxo).
# Mantida como constante módulo para compatibilidade com testes existentes.
TRANSITIONS: dict[str, str] = {
    "Ideias": "Briefing em docs/spec/00-briefing.md",
    "Spec": "Aprovação válida da spec (portão 1)",
    "Plano": "Aprovação válida do plano (portão 2)",
    "Aprovado": "Branch criada com o ID da tarefa no nome",
    "Fazendo": "`make check` verde e PR aberto",
    "Revisão": "PR mesclado (portão 3)",
}


def load_board(path: Path) -> Board:
    """Carrega o tabuleiro do caminho especificado."""
    return get_board_manager().load_board(path)


def save_board(path: Path, board: Board) -> None:
    """Salva o tabuleiro no caminho especificado."""
    get_board_manager().save_board(path, board)


def init_board(path: Path) -> Board:
    """Cria o quadro inicial (se não existir) com as 7 colunas."""
    return get_board_manager().init_board(path)


def create_card(
    path: Path,
    titulo: str,
    plano: str,
    rn: list[str] | None = None,
    branch: str = "",
) -> Card:
    """Cria um cartão em Ideias (um por tarefa, regra ao montar o plano)."""
    return get_board_manager().create_card(
        path=path, titulo=titulo, plano=plano, rn=rn, branch=branch
    )


def move_card(path: Path, card_id: str, para: str) -> Card:
    """Move o cartão um passo para a frente, ou recusa nomeando a exigência."""
    return get_board_manager().move_card(path, card_id, para)


def transition_requirements() -> dict[str, str]:
    """Exigência de saída de cada coluna (tabela do roadmap)."""
    return dict(TRANSITIONS)