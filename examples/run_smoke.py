"""
Standalone smoke runner — feeds a tiny story through the adapter end-to-end.

This is the minimum loop ATANT itself runs (just on 1835 questions, not 3).
Use it to sanity-check a new backend before plugging it into the real
ATANT evaluation harness.

Run:
    python examples/run_smoke.py
"""
import asyncio

from atant_adapter import ATANTAdapter, InMemoryBackend, Query


STORY = {
    "story_id": "smoke-1",
    "turns": [
        {"speaker": "user", "text": "My name is Alice and I live in Madrid."},
        {"speaker": "user", "text": "I work as a marine biologist."},
        {"speaker": "user", "text": "My favorite color is teal."},
    ],
    "questions": [
        {"question_id": "q1", "text": "Where does Alice live?", "expected": "Madrid"},
        {"question_id": "q2", "text": "What is Alice's profession?", "expected": "biologist"},
        {"question_id": "q3", "text": "What color does Alice prefer?", "expected": "teal"},
    ],
}


async def main() -> None:
    adapter = ATANTAdapter(InMemoryBackend())

    await adapter.write_story(STORY["story_id"], STORY["turns"])

    passed = 0
    for q in STORY["questions"]:
        result = await adapter.read_query(
            Query(
                story_id=STORY["story_id"],
                question_id=q["question_id"],
                text=q["text"],
            )
        )
        hit = any(q["expected"].lower() in f.text.lower() for f in result.facts)
        marker = "PASS" if hit else "FAIL"
        print(f"  [{marker}] {q['question_id']}: {q['text']}")
        if hit:
            passed += 1

    print(f"\nResult: {passed}/{len(STORY['questions'])} questions matched")
    print(f"Stats: {await adapter.stats()}")


if __name__ == "__main__":
    asyncio.run(main())
