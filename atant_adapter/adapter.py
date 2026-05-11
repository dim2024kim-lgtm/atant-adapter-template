"""
ATANTAdapter — thin orchestration layer over a MemoryBackend.

Responsibilities:
- Enforce that write_path and read_path stay independent
- Provide batch operations for feeding whole stories
- Reset semantics for ATANT compliance modes (isolated vs cumulative)

The adapter does NOT implement checkpoints (CP1-CP10) — those belong to ATANT's
evaluation harness, which inspects the backend's behavior through this adapter.
See ATANT_Standard_v1.0.md for checkpoint definitions.
"""
from __future__ import annotations

from atant_adapter.interfaces import Fact, MemoryBackend, Query, ReadResult, Turn


class ATANTAdapter:
    """
    Wraps a MemoryBackend and exposes write_path / read_path / reset
    in the shape ATANT evaluation harness expects.
    """

    def __init__(self, backend: MemoryBackend) -> None:
        self._backend = backend

    async def write_turn(self, turn: Turn) -> list[Fact]:
        return await self._backend.write(turn)

    async def write_story(self, story_id: str, turns: list[dict]) -> list[Fact]:
        """
        Feed a whole story (list of turn dicts) through the write path.
        Useful for ATANT compliance modes that ingest before querying.
        """
        all_facts: list[Fact] = []
        for i, raw in enumerate(turns):
            turn = Turn(
                story_id=story_id,
                turn_index=raw.get("turn_index", i),
                speaker=raw["speaker"],
                text=raw["text"],
                metadata=raw.get("metadata", {}),
            )
            facts = await self._backend.write(turn)
            all_facts.extend(facts)
        return all_facts

    async def read_query(self, query: Query) -> ReadResult:
        return await self._backend.read(query)

    async def reset(self, story_id: str | None = None) -> None:
        await self._backend.reset(story_id)

    async def stats(self) -> dict:
        return await self._backend.stats()
