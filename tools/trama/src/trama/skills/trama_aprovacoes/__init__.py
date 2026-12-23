"""Skill trama-aprovacoes: verifica e gerencia aprovações humanas (T-12).

A lógica vive em ``trama.approvals`` (funções como ``verify_approvals`` e
``latest_valid_approval``); esta skill re-exporta a interface para quem a chama
como skill.
"""

from trama.approvals import (
    latest_valid_approval,
    record_approval,
    verify_approvals,
)

__all__ = ["latest_valid_approval", "record_approval", "verify_approvals"]
