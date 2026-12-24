"""Skill trama-entrevista: Extracts structured Spec from a Markdown briefing."""

import re
from pathlib import Path

from trama.contracts.spec import RegraNegocio, Spec


def extract_spec_from_briefing(
    briefing_path: Path, project_name: str = "MyApplication"
) -> Spec:
    """Reads a Markdown briefing file and extracts ID, briefing, goals, and business rules."""
    content = briefing_path.read_text(encoding="utf-8")

    # Extract title or use default
    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    project_name = title_match.group(1).strip() if title_match else project_name

    # Extract goals (sections with 'Objetivos' or 'Goals')
    goals = []
    for match in re.finditer(
        r"##\s+Objetivos?\n(.*?)(?=\n##|\Z)", content, re.DOTALL | re.IGNORECASE
    ):
        lines = match.group(1).strip().split("\n")
        for line in lines:
            cleaned = re.sub(r"^[-*]\s*", "", line).strip()
            if cleaned:
                goals.append(cleaned)

    if not goals:
        goals = ["Develop the application according to the briefing."]

    # Extract business rules (pattern RN-001 or similar)
    rules = []
    rn_matches = re.finditer(r"(RN-\d{1,3}):\s*(.*)", content)
    for m in rn_matches:
        rn_id = m.group(1)
        description = m.group(2).strip()
        rules.append(
            RegraNegocio(
                id=rn_id,
                regra=description,
                exemplo=f"Example of {rn_id}",
                teste_esperado=f"test_{rn_id.lower()}",
                origem="briefing",
            )
        )

    if not rules:
        rules.append(
            RegraNegocio(
                id="RN-01",
                regra="The application must work correctly.",
                exemplo="User accesses the home page",
                teste_esperado="test_rn01_basic",
                origem="generated",
            )
        )

    return Spec(
        versao=1,
        briefing=content[:500],  # First 500 chars as briefing summary
        objetivos=goals,
        regras=rules,
    )
