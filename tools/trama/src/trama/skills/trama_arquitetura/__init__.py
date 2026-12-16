"""Skill trama-arquitetura: generate the FastAPI-MVC project skeleton.

Refactored to delegate to the SkeletonService (Singleton) in
``trama.services`` — DRY: the generation logic lives in one place (SRP).
"""

from trama.contracts.spec import Spec
from trama.services import get_skeleton_service


def generate_skeleton(spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
    """Return the FastAPI-MVC skeleton file dictionary.

    Delegates to :class:`trama.services.SkeletonService`.
    """
    return get_skeleton_service().generate(spec, project_name)
