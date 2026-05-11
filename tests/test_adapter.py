"""Smoke tests for the InMemoryBackend + ATANTAdapter wiring."""
import pytest

from atant_adapter import ATANTAdapter, InMemoryBackend, Query


@pytest.mark.asyncio
async def test_write_then_read_returns_matched_facts():
    adapter = ATANTAdapter(InMemoryBackend())

    await adapter.write_story(
        "story-1",
        [
            {"speaker": "user", "text": "I bought a red car last Tuesday"},
            {"speaker": "assistant", "text": "Congratulations on the purchase"},
            {"speaker": "user", "text": "I plan to drive it to Boston next week"},
        ],
    )

    result = await adapter.read_query(
        Query(story_id="story-1", question_id="q1", text="Where will the user drive?")
    )

    assert any("Boston" in f.text for f in result.facts)


@pytest.mark.asyncio
async def test_write_is_idempotent_on_same_turn():
    adapter = ATANTAdapter(InMemoryBackend())

    turns = [{"turn_index": 0, "speaker": "user", "text": "Hello"}]
    await adapter.write_story("story-1", turns)
    await adapter.write_story("story-1", turns)

    stats = await adapter.stats()
    assert stats["facts_count"] == 1, "duplicate turn must not create duplicate facts"


@pytest.mark.asyncio
async def test_reset_with_story_id_clears_only_that_story():
    adapter = ATANTAdapter(InMemoryBackend())

    await adapter.write_story("a", [{"speaker": "u", "text": "alpha"}])
    await adapter.write_story("b", [{"speaker": "u", "text": "beta"}])

    await adapter.reset("a")

    stats = await adapter.stats()
    assert stats["stories_count"] == 1
    assert stats["facts_count"] == 1


@pytest.mark.asyncio
async def test_reset_without_story_id_clears_everything():
    adapter = ATANTAdapter(InMemoryBackend())

    await adapter.write_story("a", [{"speaker": "u", "text": "alpha"}])
    await adapter.write_story("b", [{"speaker": "u", "text": "beta"}])

    await adapter.reset()

    stats = await adapter.stats()
    assert stats["stories_count"] == 0
    assert stats["facts_count"] == 0


@pytest.mark.asyncio
async def test_read_does_not_mutate_state():
    adapter = ATANTAdapter(InMemoryBackend())

    await adapter.write_story("s", [{"speaker": "u", "text": "stateful"}])
    stats_before = await adapter.stats()

    for _ in range(5):
        await adapter.read_query(
            Query(story_id="s", question_id="q", text="anything stateful")
        )

    stats_after = await adapter.stats()
    assert stats_before == stats_after, "read_path must not mutate storage"
