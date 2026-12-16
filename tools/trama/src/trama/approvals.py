"""T-12: aprovações humanas (RN-503).

Cada aprovação é um arquivo JSON em ``.trama/approvals/`` guardando o
hash SHA-256 do documento normalizado (LF, sem espaços no fim das
linhas). Mudou o documento, a aprovação deixa de valer. O histórico
fica no git; o CI roda ``verify-approvals`` e recusa o PR se uma
aprovação foi criada por commit do bot ou do agente.

Refatorado para delegar para a camada de serviços (ApprovalRegistry Singleton),
mantendo a API pública existente para compatibilidade com testes.
Aplica os princípios SOLID:
- SRP: ApprovalRegistry separa criação, carga e verificação de aprovações
- DIP: depende de abstrações (Protocol), não de implementações
- Singleton: única instância gerencia o registro de aprovações
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from trama.services import (
    APPROVALS_DIR,
    BOT_AUTHOR_PATTERNS,
    get_approval_registry,
)

# Exports for backward compatibility with tests
__all__ = [
    "approval_path",
    "compute_document_hash",
    "latest_valid_approval",
    "record_approval",
    "verify_approvals",
    "_is_bot_author",
    "_approve_home_directory",
    "_git_config_approver",
    "APPROVALS_DIR",
]


def _approve_home_directory(root: Path) -> Path:
    """Raiz onde ficam as aprovações (``<root>/.trama/approvals``)."""
    return root / APPROVALS_DIR


def approval_path(root: Path, tipo: str, documento: str, em: str) -> Path:
    """Caminho .trama/approvals/<tipo>-<slug-doc>-<data>.json."""
    return get_approval_registry()._approval_path(root, tipo, documento, em)


def compute_document_hash(doc_path: Path) -> str:
    """SHA-256 do documento normalizado (LF, sem espaços no fim das linhas).

    Bytes são lidos e os fins de linha normalizados explicitamente
    (CRLF/CR → LF), para que CRLF e LF produzam o mesmo hash.
    """
    return get_approval_registry().compute_document_hash(doc_path)


def record_approval(
    root: Path,
    tipo: str,
    documento: str,
    aprovado_por: str,
    origem: str,
    observacoes: str = "",
    em: str = "",
) -> Path:
    """Grava uma nova aprovação calculando o hash do documento atual.

    Para plano (T-14), grava tarefa e escopo das tarefas no arquivo.
    """
    return get_approval_registry().record_approval(
        root=root,
        tipo=tipo,
        documento=documento,
        aprovado_por=aprovado_por,
        origem=origem,
        observacoes=observacoes,
        em=em,
    )


def _is_bot_author(name: str, email: str) -> bool:
    """True se o autor do commit é bot/CI (padrões conhecidos).

    Função pura: a classificação não admite aprovação criada por bot.
    """
    import re

    who = f"{name} {email}".lower()
    return any(re.search(p, who, re.IGNORECASE) for p in BOT_AUTHOR_PATTERNS)


def _last_commit_author(root: Path, file_rel: Path) -> tuple[str, str] | None:
    return get_approval_registry()._last_commit_author(root, file_rel)


def latest_valid_approval(root: Path, tipo: str, doc_path: Path) -> dict | None:
    """A mais recente aprovação de ``tipo`` cujo hash bate com o documento.

    Cada aprovação é um arquivo novo; vale a mais recente cujo hash
    bate com o documento atual. Sem aprovação válida, devolve None.
    """
    return get_approval_registry().latest_valid_approval(root, tipo, doc_path)


def verify_approvals(root: Path) -> list[str]:
    """Conferência de CI: hash bate e autor do commit não é bot.

    Devolve a lista de problemas (vazia = verde).
    """
    return get_approval_registry().verify_approvals(root)


def _git_config_approver(root: Path) -> str:
    """Aprovador padrão: ``$TRAMA_APPROVED_BY`` > ``git config user.*``.

    Usado quando ninguém especificou quem aprovou via --by.
    """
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