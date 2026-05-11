"""
Reference InMemoryBackend — simple dict-based implementation of MemoryBackend.

Real-world adapters replace this with their own storage: SQLite, Postgres+pgvector,
Qdrant, Chroma, a knowledge graph, or a custom RAG pipeline. The Protocol is the
only contract that must hold.
"""
from __future__ import annotations

import uuid
from collections import defaultdict

from atant_adapter.interfaces import Fact, Query, ReadResult, Turn


class InMemoryBackend:
    """
    Dict-based reference backend. Stores turns verbatim and treats each turn
    as a single fact. Retrieval is naive substring match over fact text.

    Replace this with a real retrieval strategy in production. The point of
    this class is to demonstrate the contract, not to score well on ATANT.
    """

    def __init__(self) -> None:
        self._facts_by_story: dict[str, dict[str, Fact]] = defaultdict(dict)
        self._seen_turns: set[tuple[str, int]] = set()

    async def write(self, turn: Turn) -> list[Fact]:
        key = (turn.story_id, turn.turn_index)
        if key in self._seen_turns:
            return []

        self._seen_turns.add(key)

        fact = Fact(
            fact_id=str(uuid.uuid4()),
            text=f"{turn.speaker}: {turn.text}",
            source_turns=[turn.turn_index],
        )
        self._facts_by_story[turn.story_id][fact.fact_id] = fact
        return [fact]

    async def read(self, query: Query) -> ReadResult:
        facts = list(self._facts_by_story.get(query.story_id, {}).values())

        terms = [t.lower() for t in query.text.split() if len(t) > 3]
        matched = [
            f for f in facts
            if any(term in f.text.lower() for term in terms)
        ]

        return ReadResult(
            facts=matched,
            answer_text=None,
            confidence=1.0 if matched else 0.0,
        )

    async def reset(self, story_id: str | None = None) -> None:
        if story_id is None:
            self._facts_by_story.clear()
            self._seen_turns.clear()
            return

        self._facts_by_story.pop(story_id, None)
        self._seen_turns = {
            (sid, idx) for (sid, idx) in self._seen_turns if sid != story_id
        }

    async def stats(self) -> dict:
        return {
            "stories_count": len(self._facts_by_story),
            "facts_count": sum(len(f) for f in self._facts_by_story.values()),
            "turns_seen": len(self._seen_turns),
        }
