"""T-12: human approvals (RN-503).

Each approval is a JSON file under ``.trama/approvals/`` holding the
SHA-256 hash of the normalized document (LF, no trailing spaces at line
ends). Once the document changes, the approval no longer counts. The
history lives in git; CI runs ``verify-approvals`` and refuses the PR
when an approval was created by a bot or agent commit.

Refactored to delegate to the service layer (ApprovalRegistry Singleton),
keeping the existing public API for compatibility with tests.
Applies SOLID principles:
- SRP: ApprovalRegistry isolates approval creation, loading and verification
- DIP: depends on abstractions (Protocol), not implementations
- Singleton: a single instance manages the approval registry
"""

from __future__ import annotations

from pathlib import Path

from trama.services import APPROVALS_DIR, get_approval_registry

__all__ = [
    "APPROVALS_DIR",
    "_approve_home_directory",
    "_is_bot_author",
    "approval_path",
    "compute_document_hash",
    "latest_valid_approval",
    "record_approval",
    "verify_approvals",
]


def _approve_home_directory(root: Path) -> Path:
    """Root directory holding the approvals (``<root>/.trama/approvals``)."""
    return root / APPROVALS_DIR


def _is_bot_author(name: str, email: str) -> bool:
    """Pure check (no git): True when the author looks like a bot/CI.

    Patterns cover trama-ci, GitHub Actions runners and ``[bot]`` suffixes.
    """
    return get_approval_registry()._is_bot_author(name, email)


def approval_path(root: Path, tipo: str, documento: str, em: str) -> Path:
    """Path .trama/approvals/<tipo>-<slug-doc>-<date>.json."""
    return get_approval_registry()._approval_path(root, tipo, documento, em)


def compute_document_hash(doc_path: Path) -> str:
    """SHA-256 of the normalized document (LF, no trailing spaces).

    Bytes are read and line endings normalized explicitly
    (CRLF/CR → LF), so that CRLF and LF produce the same hash.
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
    """Record a new approval, computing the hash of the current document.

    For plan (T-14), records task id and task scope in the file.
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


def latest_valid_approval(root: Path, tipo: str, doc_path: Path) -> dict | None:
    """The most recent ``tipo`` approval whose hash matches the document.

    Each approval is a new file; the most recent one whose hash matches
    the current document wins. With no valid approval, returns None.
    """
    return get_approval_registry().latest_valid_approval(root, tipo, doc_path)


def verify_approvals(root: Path) -> list[str]:
    """CI check: hash matches and commit author is not a bot.

    Returns the list of problems (empty = green).
    """
    return get_approval_registry().verify_approvals(root)


def _git_config_approver(root: Path) -> str:
    """Default approver: ``$TRAMA_APPROVED_BY`` > ``git config user.*``.

    Used when nobody specified who approved via --by.
    """
    return get_approval_registry()._git_config_approver(root)
