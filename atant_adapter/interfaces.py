"""
Core interfaces for an ATANT adapter.

Two paths matter, per ATANT v1.0:
- write_path:  conversation turns flow in, the system stores facts derived from them
- read_path:   verification queries flow in, the system returns matched facts

A MemoryBackend is anything that implements these two paths. Storage choice
(in-memory dict, SQLite, vector DB, knowledge graph, custom RAG) is opaque
to ATANT — only the contract matters.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class Turn:
    """One conversation turn fed through the write path."""
    story_id: str
    turn_index: int
    speaker: str
    text: str
    metadata: dict = field(default_factory=dict)


@dataclass
class Fact:
    """A single fact extracted/stored by the backend from one or more turns."""
    fact_id: str
    text: str
    source_turns: list[int]
    confidence: float = 1.0
    metadata: dict = field(default_factory=dict)


@dataclass
class Query:
    """A verification question fed through the read path."""
    story_id: str
    question_id: str
    text: str
    question_type: str = "factual"
    metadata: dict = field(default_factory=dict)


@dataclass
class ReadResult:
    """Result returned from the read path for one query."""
    facts: list[Fact]
    answer_text: str | None = None
    confidence: float = 1.0
    metadata: dict = field(default_factory=dict)


@runtime_checkable
class MemoryBackend(Protocol):
    """
    The contract a memory system must satisfy to be ATANT-evaluable.

    Implementations choose their own storage and retrieval mechanism.
    The two paths must be independent — feeding the same turn twice should
    be idempotent (no duplicate facts), and reads must not mutate state.
    """

    async def write(self, turn: Turn) -> list[Fact]:
        """
        write_path: ingest one conversation turn.
        Returns the facts derived/updated from this turn (may be empty).
        Must be idempotent on (story_id, turn_index).
        """
        ...

    async def read(self, query: Query) -> ReadResult:
        """
        read_path: answer one verification query.
        Must not mutate storage. Returns matched facts and optional answer text.
        """
        ...

    async def reset(self, story_id: str | None = None) -> None:
        """
        Clear storage. If story_id is given, clear only that story (for
        ATANT isolated mode). If None, clear everything.
        """
        ...

    async def stats(self) -> dict:
        """
        Return current storage state (facts count, stories count, etc.).
        Used for sanity checks and diagnostics, not by ATANT itself.
        """
        ...
