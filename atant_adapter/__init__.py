"""
atant_adapter — template for building ATANT-compatible memory system adapters.

ATANT (https://github.com/Kenotic-Labs/ATANT) is a model-independent evaluation
framework for AI continuity. It tests systems through 10 checkpoints across
write paths and read paths, without an LLM in the evaluation loop.

This package provides:
- MemoryBackend Protocol — what your storage must implement
- ATANTAdapter — wraps a backend, separates write_path and read_path
- FastAPI server — optional HTTP transport (ATANT itself is transport-agnostic)
- InMemoryBackend — reference implementation for tests and smoke runs
"""
from atant_adapter.interfaces import MemoryBackend, Turn, Fact, Query, ReadResult
from atant_adapter.adapter import ATANTAdapter
from atant_adapter.storage import InMemoryBackend

__version__ = "0.1.0"
__all__ = [
    "MemoryBackend",
    "Turn",
    "Fact",
    "Query",
    "ReadResult",
    "ATANTAdapter",
    "InMemoryBackend",
]
