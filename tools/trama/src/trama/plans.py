"""T-11: plan creation (docs/plans/NNN-slug.md).

A plan is born from the approved spec: the spec hash goes into the
frontmatter, each business rule becomes a single-layer task with up to
5 files (glob accepted) and one test name per rule. The body explains
the context in up to one page; the ``arquivos`` list is what the scope
hook allows for editing.

This module keeps the existing public API (module-level functions)
delegating to the service layer in ``trama.services``, which implements
SOLID principles (SRP, OCP, DIP, Singleton).
"""

from __future__ import annotations

import re
from io import StringIO
from pathlib import Path

import yaml

from trama.contracts.plan import Plan
from trama.contracts.spec import Spec
from trama.services import PlanNumberService, get_plan_service


def next_plan_number(plans_dir: Path) -> int:
    """Next NNN number based on existing plans (001-becomes-002)."""
    return PlanNumberService().next(plans_dir)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "plano"


def create_plan(spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
    """Generate a valid Plan from an approved Spec (T-11).

    Delegates to :class:`trama.services.PlanService` (Singleton).

    Raises:
        ValueError: If the spec has no objectives.
    """
    return get_plan_service().generate(spec, plans_dir, titulo)


def render_plan_markdown(plan: Plan, contexto: str = "") -> str:
    """Serialize the plan to Markdown with YAML frontmatter (T-06 format)."""
    data = plan.model_dump(exclude_none=True)
    buf = StringIO()
    yaml.safe_dump(data, buf, sort_keys=False, allow_unicode=True, width=88)
    body = contexto.strip() or (
        f"# Plano {plan.id} — {plan.titulo}\n\n"
        "Cada tarefa toca uma única camada e declara os arquivos permitidos — "
        "glob aceito. É essa lista que o hook de escopo libera para edição."
    )
    return f"---\n{buf.getvalue()}---\n\n{body}\n"


def write_plan_file(plan: Plan, plans_dir: Path, contexto: str = "") -> Path:
    """Write docs/plans/NNN-slug.md and return the path."""
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan.id}-{_slugify(plan.titulo)}.md"
    path.write_text(render_plan_markdown(plan, contexto), encoding="utf-8")
    return path
