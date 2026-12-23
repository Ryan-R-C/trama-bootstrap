"""Skill trama-regras: extracts business rules from approved briefing (T-11).

Logic lives in ``trama.rules`` (function ``extract_business_rules_from_spec``);
this skill re-exports the interface for invocation as a skill.
"""

from trama.rules import extract_business_rules_from_spec  # noqa: F401
