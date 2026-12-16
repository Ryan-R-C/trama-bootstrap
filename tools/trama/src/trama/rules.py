"""T-11: extrai e formaliza regras de negócio do briefing aprovado."""

from __future__ import annotations

import re
from pathlib import Path

from trama.contracts.spec import RegraNegocio


def extract_business_rules_from_spec(spec_dir: Path) -> tuple[list[RegraNegocio], list[str]]:
    """Extrai regras de negócio de docs/spec/01-objetivos.md e briefing.

    Aplica a fórmula métrica → processo → pessoas → tecnologia.

    Returns:
        (regras, fora_de_escopo): tuple de regras e itens fora de escopo
    """
    objetivos_path = spec_dir / "01-objetivos.md"
    briefing_path = spec_dir / "00-briefing.md"
    fora_de_escopo_path = spec_dir / "03-fora-de-escopo.md"

    regras: list[RegraNegocio] = []
    fora_de_escopo: list[str] = []

    # Ler objetivos
    objetivos = []
    if objetivos_path.exists():
        objetivos = [
            line.strip()
            for line in objetivos_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    # Ler briefing para extrair regras existentes
    briefing_content = ""
    if briefing_path.exists():
        briefing_content = briefing_path.read_text(encoding="utf-8")

    # Extrair regras já definidas no briefing (padrão RN-XXX)
    rn_matches = list(re.finditer(r"(RN-\d{1,3}):\s*(.+?)(?=\nRN-\d{1,3}|$)", briefing_content, re.DOTALL))

    for i, m in enumerate(rn_matches, 1):
        rn_id = m.group(1)
        regra_texto = m.group(2).strip()

        # Extrair exemplo se houver no briefing
        exemplo_match = re.search(r"exemplo[s]?:\s*(.+?)(?=\n|\Z)", briefing_content[m.end():], re.IGNORECASE)
        exemplo = exemplo_match.group(1).strip() if exemplo_match else f"Exemplo concreto para {rn_id}"

        regras.append(
            RegraNegocio(
                id=rn_id,
                regra=regra_texto,
                exemplo=exemplo,
                teste_esperado=f"test_{rn_id.lower().replace('-', '_')}",
                origem=f"briefing:{briefing_path.name}",
            )
        )

    # Se não houver regras no briefing, criar a partir dos objetivos
    if not regras and objetivos:
        for i, objetivo in enumerate(objetivos[:5], 1):  # Limitar a 5 regras
            regras.append(
                RegraNegocio(
                    id=f"RN-{i:03d}",
                    regra=f"{objetivo}",
                    exemplo=f"Exemplo: comportamento esperado conforme '{objetivo[:50]}...'",
                    teste_esperado=f"test_rn{i:03d}_basico",
                    origem="objetivos",
                )
            )

    # Ler fora de escopo
    if fora_de_escopo_path.exists():
        fora_de_escopo = [
            line.strip()
            for line in fora_de_escopo_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    return regras, fora_de_escopo