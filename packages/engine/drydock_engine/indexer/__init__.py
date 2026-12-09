"""FastAPI route indexer: stdlib `ast` only, no IO (REQ-ENG-001 to REQ-ENG-005)."""

from drydock_engine.indexer.routes import index_routes

__all__ = ["index_routes"]
