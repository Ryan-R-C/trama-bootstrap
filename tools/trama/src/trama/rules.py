"""T-11: Extracts and formalizes business rules from approved briefing."""

from __future__ import annotations

import re
from pathlib import Path

from trama.contracts.spec import RegraNegocio


def extract_business_rules_from_spec(
    spec_dir: Path,
) -> tuple[list[RegraNegocio], list[str]]:
    """Extract business rules from docs/spec/01-objetivos.md and briefing.

    Applies metric -> process -> people -> technology pattern.

    Returns:
        (rules, out_of_scope): Tuple containing rules list and out of scope items list.
    """
    goals_path = spec_dir / "01-objetivos.md"
    briefing_path = spec_dir / "00-briefing.md"
    out_of_scope_path = spec_dir / "03-fora-de-escopo.md"

    rules: list[RegraNegocio] = []
    out_of_scope: list[str] = []

    # Read goals
    goals = []
    if goals_path.exists():
        goals = [
            line.strip()
            for line in goals_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    # Read briefing to extract existing rules
    briefing_content = ""
    if briefing_path.exists():
        briefing_content = briefing_path.read_text(encoding="utf-8")

    # Extract rules already defined in briefing (RN-XXX pattern)
    rn_matches = list(
        re.finditer(
            r"(RN-\d{1,3}):\s*(.+?)(?=\nRN-\d{1,3}|$)", briefing_content, re.DOTALL
        )
    )

    for i, match in enumerate(rn_matches, 1):
        rn_id = match.group(1)
        rule_text = match.group(2).strip()

        # Extract example if present in briefing
        example_match = re.search(
            r"exemplo[s]?:\s*(.+?)(?=\n|\Z)",
            briefing_content[match.end() :],
            re.IGNORECASE,
        )
        example = (
            example_match.group(1).strip()
            if example_match
            else f"Concrete example for {rn_id}"
        )

        rules.append(
            RegraNegocio(
                id=rn_id,
                regra=rule_text,
                exemplo=example,
                teste_esperado=f"test_{rn_id.lower().replace('-', '_')}",
                origem=f"briefing:{briefing_path.name}",
            )
        )

    # If no rules in briefing, create from goals
    if not rules and goals:
        for i, goal in enumerate(goals[:5], 1):  # Limit to 5 rules
            rules.append(
                RegraNegocio(
                    id=f"RN-{i:03d}",
                    regra=f"{goal}",
                    exemplo=f"Example: expected behavior according to '{goal[:50]}...'",
                    teste_esperado=f"test_rn{i:03d}_basic",
                    origem="objetivos",
                )
            )

    # Read out of scope items
    if out_of_scope_path.exists():
        out_of_scope = [
            line.strip()
            for line in out_of_scope_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    return rules, out_of_scope
