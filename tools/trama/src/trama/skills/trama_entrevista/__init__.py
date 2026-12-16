"""Skill trama-entrevista: extract a structured Spec from a Markdown briefing."""

import re
from pathlib import Path

from trama.contracts.spec import RegraNegocio, Spec


def extract_spec_from_briefing(
    briefing_path: Path, project_name: str = "MinhaAplicacao"
) -> Spec:
    """Read a Markdown briefing file and extract id, briefing, objectives and business rules."""
    content = briefing_path.read_text(encoding="utf-8")

    # Extract objectives (sections headed 'Objetivo' or 'Goals')
    objetivos = []
    for match in re.finditer(
        r"##\s+Objetivos?\n(.*?)(?=\n##|\Z)", content, re.DOTALL | re.IGNORECASE
    ):
        lines = match.group(1).strip().split("\n")
        for line in lines:
            cleaned = re.sub(r"^[-*]\s*", "", line).strip()
            if cleaned:
                objetivos.append(cleaned)

    if not objetivos:
        objetivos = ["Desenvolver a aplicação conforme briefing."]

    # Extract business rules (RN-001 pattern or similar)
    regras = []
    rn_matches = re.finditer(r"(RN-\d{1,3}):\s*(.*)", content)
    for m in rn_matches:
        rn_id = m.group(1)
        descricao = m.group(2).strip()
        regras.append(
            RegraNegocio(
                id=rn_id,
                regra=descricao,
                exemplo=f"Exemplo de {rn_id}",
                teste_esperado=f"test_{rn_id.lower()}",
                origem="briefing",
            )
        )

    if not regras:
        regras.append(
            RegraNegocio(
                id="RN-01",
                regra="A aplicação deve funcionar corretamente.",
                exemplo="Usuário acessa a página inicial",
                teste_esperado="test_rn01_basico",
                origem="gerado",
            )
        )

    return Spec(
        versao=1,
        briefing=content[:500],  # First 500 chars as briefing summary
        objetivos=objetivos,
        regras=regras,
    )
