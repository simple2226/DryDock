"""App-level facts: CORS configuration, routers and prefixes, Mongo collections (REQ-ENG-006).

T010 provides only this hook so the indexer core can call it; T011 fills it in.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from drydock_engine.indexer.modules import Project
from drydock_engine.indexer.routers import RouterDef
from drydock_engine.types import CorsConfig


@dataclass(frozen=True, slots=True)
class AppFacts:
    cors: tuple[CorsConfig, ...] = ()
    routers: tuple[tuple[str, str], ...] = ()
    collections: tuple[str, ...] = ()


def collect_app_facts(project: Project, routers: Sequence[RouterDef]) -> AppFacts:
    """Collect app-level facts from the parsed modules. Not implemented until T011."""
    del project, routers
    return AppFacts()
