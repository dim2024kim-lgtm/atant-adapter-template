# atant-adapter-template

A **Python template for building memory system adapters compatible with
[ATANT](https://github.com/Kenotic-Labs/ATANT)** — the open evaluation framework
for AI continuity (250 stories, 1835 verification questions, 10 checkpoints,
no LLM in the evaluation loop).

This template gives you the architectural skeleton: clear `write_path` /
`read_path` separation, a `MemoryBackend` Protocol, a reference in-memory
backend, an optional FastAPI HTTP wrapper, and a smoke runner. Replace the
backend with your real storage and you're ready to plug into the ATANT
evaluation harness.

## Why this template

ATANT is **transport-agnostic and storage-agnostic by design**. The standard
defines checkpoints (CP1–CP10) and compliance levels (Core / Stress /
Cumulative / Scale), but not the API surface. That means every team building
an ATANT-evaluable system has to make the same architectural choices over
again — how to separate write/read paths, what the adapter contract looks
like, how to expose it to an external evaluator.

This template encodes one reasonable answer:

- **`MemoryBackend` Protocol** — minimal contract any storage must satisfy
- **`ATANTAdapter`** — thin orchestration layer over the backend
- **FastAPI server** (optional) — when the evaluator runs in another process
- **`InMemoryBackend`** — reference implementation for tests and smoke runs

Fork it, drop in your storage, get to actual ATANT evaluation in a day.

## What ATANT measures (one-paragraph refresher)

ATANT evaluates **continuity** — the ability to persist, update, disambiguate,
and reconstruct meaningful context across time. It feeds your system 250
short stories (≈6 turns each) through the write path, then asks 1835
verification questions through the read path. Compliance levels:

| Level | Stories | Mode | What it stresses |
|---|---|---|---|
| **Core** | 50 | isolated | basic per-story correctness |
| **Stress** | 250 | isolated | generalization across narratives |
| **Cumulative** | 50 | multi-turn | disambiguation under shared state |
| **Scale** | 250 | multi-turn | disambiguation at scale |

Pass thresholds: Gold 100%, Silver 95–99%, Bronze 90–94% on Checkpoint 8.

For the full standard see `docs/ATANT_Standard_v1.0.md` in the ATANT repo.

## Quick start

```bash
git clone https://github.com/dim2024kim-lgtm/atant-adapter-template.git
cd atant-adapter-template

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
```

### Run the smoke test

```bash
python examples/run_smoke.py
```

Output:

```
  [PASS] q1: Where does Alice live?
  [PASS] q2: What is Alice's profession?
  [PASS] q3: What color does Alice prefer?

Result: 3/3 questions matched
Stats: {'stories_count': 1, 'facts_count': 3, 'turns_seen': 3}
```

### Run the test suite

```bash
pytest
```

Five tests cover: write/read round-trip, idempotency, per-story reset,
global reset, and read-path non-mutation.

### Start the HTTP server (optional)

```bash
atant-adapter
```

Server listens on `http://localhost:8000` with these endpoints:

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | — | `{"status": "ok"}` |
| GET | `/stats` | — | `{"stories_count", "facts_count", "turns_seen"}` |
| POST | `/write` | `TurnPayload` | `{"facts": [...]}` |
| POST | `/read` | `QueryPayload` | `{"facts", "answer_text", "confidence"}` |
| POST | `/reset` | `{"story_id": "..." \| null}` | `{"status", "scope"}` |

The HTTP shape is a **suggested convention**, not part of ATANT itself.
Adjust to whatever your evaluator harness expects.

## Replacing the backend

Implement the `MemoryBackend` Protocol with your real storage. Required
methods:

```python
class MyBackend:
    async def write(self, turn: Turn) -> list[Fact]: ...
    async def read(self, query: Query) -> ReadResult: ...
    async def reset(self, story_id: str | None = None) -> None: ...
    async def stats(self) -> dict: ...
```

Then wire it in:

```python
from atant_adapter import ATANTAdapter
from my_module import MyBackend

adapter = ATANTAdapter(MyBackend(...))
```

### Two invariants the Protocol enforces

1. **`write` must be idempotent on `(story_id, turn_index)`.**
   Feeding the same turn twice must not create duplicate facts.
   ATANT may re-feed turns during cumulative mode — your backend
   must handle that without state drift.

2. **`read` must not mutate storage.**
   Reading the same query twice must return the same result.
   This is what makes per-story reset meaningful and what
   distinguishes read_path from write_path semantically.

The test suite verifies both invariants on the reference backend.
Run it against your implementation as well.

## What this template does NOT include

- **The ATANT corpus.** Get it from
  [Kenotic-Labs/ATANTV1.0-corpus](https://github.com/Kenotic-Labs/ATANTV1.0-corpus)
- **Checkpoint implementations (CP1–CP10).** These belong to the ATANT
  evaluation harness, which inspects your backend through the adapter.
  See `docs/ATANT_Standard_v1.0.md` in the ATANT repo for definitions.
- **A real retrieval strategy.** The reference backend is intentionally
  naive (substring match). Replace it with embeddings, graph traversal,
  RAG, or whatever fits your continuity model.

## Design choices

**Why an async Protocol?**
Most production memory backends are I/O-bound (network calls to vector DB,
disk-backed storage). `async` is the lowest-friction primitive for that
in modern Python. Synchronous backends can wrap their methods in
`asyncio.to_thread()`.

**Why FastAPI for the optional server?**
Auto-generated OpenAPI schema (`http://localhost:8000/docs`) makes the
adapter directly testable from a browser, and Pydantic models give you
input validation for free. The server is optional — call the adapter
as a Python library directly when the evaluator lives in the same process.

**Why separate `Turn` and `Fact` dataclasses?**
A turn is what the user/assistant said. A fact is what your backend
chose to extract and store. The distinction matters for ATANT —
checkpoint 8 (the main scoring metric) evaluates facts, not turns.
Some backends store turns 1:1 as facts; others extract multiple facts
per turn; others coalesce many turns into one fact. The Protocol
doesn't constrain you.

**Why no built-in checkpoint logic?**
Checkpoints are the *evaluator's* concern, not the adapter's. Mixing
them would couple the system-under-test to the evaluation harness,
defeating ATANT's model-independent design.

## Project structure

```
.
├── atant_adapter/
│   ├── __init__.py        # public API
│   ├── interfaces.py      # MemoryBackend Protocol, dataclasses
│   ├── storage.py         # reference InMemoryBackend
│   ├── adapter.py         # ATANTAdapter orchestration
│   └── server.py          # optional FastAPI HTTP wrapper
├── tests/
│   └── test_adapter.py    # 5 invariant tests
├── examples/
│   └── run_smoke.py       # standalone smoke runner
├── pyproject.toml         # hatchling, ruff, pytest config
├── LICENSE                # MIT
└── README.md              # you are here
```

## License

MIT. See [LICENSE](LICENSE).

## Author

Built by [@dim2024kim-lgtm](https://github.com/dim2024kim-lgtm). For custom
adapter development against your specific memory system, AI continuity
research, or evaluation infrastructure consulting — reach out via GitHub
issues.

If this template saved you time, a ⭐ helps others find it.
