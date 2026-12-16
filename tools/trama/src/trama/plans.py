"""T-11: criação de planos (docs/plans/NNN-slug.md).

Um plano nasce do spec aprovado: o hash do spec vai para o frontmatter,
cada RN vira uma tarefa de uma única camada com até 5 arquivos (glob
aceito) e um nome de teste por RN. O corpo explica o contexto em até
uma página; a lista ``arquivos`` é o que o hook de escopo libera.

Este módulo mantém a API pública existente (funções de nível de módulo)
delegando para a camada de serviços em ``trama.services``, que implementa
os princípios SOLID (SRP, OCP, DIP, Singleton).
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from trama.contracts.plan import Plan
from trama.contracts.spec import Spec

from trama.services import (
    PlanNumberService,
    PlanBuilder,
    TaskFactory,
    get_plan_service,
)

MAX_ARQUIVOS_POR_TAREFA = 5
CAMADAS = ["model", "repository", "service", "controller", "view"]

ARQUIVOS_POR_CAMADA = {
    "model": ["app/models/{slug}.py", "tests/models/test_{slug}.py"],
    "repository": ["app/repositories/{slug}_repository.py"],
    "service": [
        "app/services/{slug}_service.py",
        "tests/services/test_{slug}_service.py",
    ],
    "controller": ["app/api/v1/{slug}.py", "tests/api/test_{slug}_api.py"],
    "view": ["app/templates/{slug}.html"],
}


def next_plan_number(plans_dir: Path) -> int:
    """Próximo número NNN com base nos planos existentes (001-vira-002)."""
    return PlanNumberService().next(plans_dir)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "plano"


def _sha256_documento(texto: str) -> str:
    """Hash SHA-256 do documento normalizado (LF, sem espaços no fim da linha)."""
    normalized = "\n".join(line.rstrip() for line in texto.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _slug_da_regra(rn_id: str, regra: str) -> str:
    palavras = re.sub(r"[^a-z0-9\s]", "", regra.lower()).split()[:4]
    return _slugify("_".join(palavras)) or rn_id.lower()


def create_plan(spec: Spec, plans_dir: Path, titulo: str = "") -> Plan:
    """Generate a valid Plan from an approved Spec (T-11).

    Delegates to :class:`trama.services.PlanService` (Singleton).

    Raises:
        ValueError: If the spec has no objectives.
    """
    return get_plan_service().generate(spec, plans_dir, titulo)


def render_plan_markdown(plan: Plan, contexto: str = "") -> str:
    """Serializa o plano em Markdown com frontmatter YAML (formato T-06)."""
    from io import StringIO

    import yaml

    data = plan.model_dump(exclude_none=True)
    buf = StringIO()
    yaml.safe_dump(data, buf, sort_keys=False, allow_unicode=True, width=88)
    corpo = contexto.strip() or (
        f"# Plano {plan.id} — {plan.titulo}\n\n"
        "Cada tarefa toca uma única camada e declara os arquivos permitidos — "
        "glob aceito. É essa lista que o hook de escopo libera para edição."
    )
    return f"---\n{buf.getvalue()}---\n\n{corpo}\n"


def write_plan_file(plan: Plan, plans_dir: Path, contexto: str = "") -> Path:
    """Grava docs/plans/NNN-slug.md e devolve o caminho."""
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan.id}-{_slugify(plan.titulo)}.md"
    path.write_text(render_plan_markdown(plan, contexto), encoding="utf-8")
    return path
