"""Skill trama-regras: extrai regras de negócio do briefing aprovado (T-11).

A lógica vive em ``trama.rules`` (função ``extract_business_rules_from_spec``);
esta skill re-exporta a interface para quem a chama como skill.
"""

from trama.rules import extract_business_rules_from_spec  # noqa: F401