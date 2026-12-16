"""Skill trama-aprovar: registra aprovação humana de spec, plano ou PR (T-06).

A lógica vive em ``trama.approvals`` (comando ``trama approve``); esta
skill re-exporta a interface para quem a chama como skill.
"""

from trama.approvals import record_approval  # noqa: F401