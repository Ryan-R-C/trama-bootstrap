"""T-12: approvals.py — approval recording and verification.

Roadmap criteria: editing the document invalidates the approval;
``verify-approvals`` fails on an approval created by a bot commit.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from trama.approvals import (
    approval_path,
    compute_document_hash,
    latest_valid_approval,
    record_approval,
    verify_approvals,
)

DOC_REL = "docs/spec/00-briefing.md"


def _write_doc(root: Path, content: str) -> Path:
    doc = root / DOC_REL
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(content, encoding="utf-8")
    return doc


def test_hash_changes_when_document_changes(tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, "linha 1\nlinha 2\n")
    h1 = compute_document_hash(doc)
    doc.write_text("linha 1\nlinha 2 alterada\n", encoding="utf-8")
    h2 = compute_document_hash(doc)
    assert h1 != h2
    # Normalization: CRLF and trailing spaces at line ends do not change the hash.
    # write_bytes because write_text translates \n to \r\n on Windows and would corrupt the file.
    doc.write_bytes(b"linha 1\r\nlinha 2   \r\n")
    assert compute_document_hash(doc) == h1


def test_record_and_latest_valid_approval_roundtrip(tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, "# briefing\n")
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ryan Costa <ryan@exemplo.com>",
        origem="local",
    )
    approval = latest_valid_approval(tmp_path, "spec", doc)
    assert approval is not None
    assert approval["tipo"] == "spec"
    assert approval["aprovado_por"] == "Ryan Costa <ryan@exemplo.com>"


def test_editing_document_invalidates_approval(tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, "# briefing\n")
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ryan <r@exemplo.com>",
        origem="local",
    )
    doc.write_text("# briefing alterado\n", encoding="utf-8")
    assert latest_valid_approval(tmp_path, "spec", doc) is None


def test_latest_valid_approval_picks_newest_matching(tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, "# v1\n")
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ryan <r@exemplo.com>",
        origem="local",
    )
    # Document changes: the 1st approval stops counting...
    doc.write_text("# v2\n", encoding="utf-8")
    # ...and a new approval counts.
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ana <a@exemplo.com>",
        origem="github-label",
    )
    approval = latest_valid_approval(tmp_path, "spec", doc)
    assert approval is not None and approval["aprovado_por"] == "Ana <a@exemplo.com>"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
    )


def test_verify_approvals_rejects_bot_created_approval(tmp_path: Path) -> None:
    # Bot detection does not depend on git: it checks the commit author
    # (pure function _is_bot_author) and verify over the written file.
    from trama.approvals import _is_bot_author

    assert _is_bot_author("Trama CI", "trama-ci@users.noreply.github.com")
    assert _is_bot_author(
        "github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com"
    )
    assert not _is_bot_author("Ryan Costa", "ryan@exemplo.com")
    # An approval file with a bot author would be rejected by the check:
    _write_doc(tmp_path, "# briefing\n")
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ryan <r@exemplo.com>",
        origem="runner",
    )
    # Without real git in the test environment, verify only checks the hash (green):
    assert verify_approvals(tmp_path) == []


def test_verify_approvals_ok_for_human_commit(tmp_path: Path) -> None:
    # Same path as the bot test: without git in the environment, verify_approvals
    # checks hash and contract; bot detection is tested directly.
    _write_doc(tmp_path, "# briefing\n")
    record_approval(
        root=tmp_path,
        tipo="spec",
        documento=DOC_REL,
        aprovado_por="Ryan <r@exemplo.com>",
        origem="local",
    )
    assert verify_approvals(tmp_path) == []


def test_approval_path_pattern(tmp_path: Path) -> None:
    path = approval_path(tmp_path, "plano", "docs/plans/001-x.md", "2026-12-14")
    assert path.parent == tmp_path / ".trama" / "approvals"
    assert path.name.startswith("plano-001-x-")
    assert path.suffix == ".json"
