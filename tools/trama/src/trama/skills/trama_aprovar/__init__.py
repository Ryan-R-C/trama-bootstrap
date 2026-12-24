"""Skill trama-aprovar: registers human approval for spec, plan, or PR (T-06).

Logic lives in ``trama.approvals`` (command ``trama approve``); this
skill re-exports the interface for invocation as a skill.
"""

from trama.approvals import record_approval  # noqa: F401
