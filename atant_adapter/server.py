"""
Optional FastAPI server exposing the adapter over HTTP.

ATANT itself is transport-agnostic — your evaluation harness can call the
adapter as a Python library directly (see examples/run_smoke.py). Use this
server when the evaluator runs in a separate process / language / container.

The HTTP shape below is a suggested convention, not part of the ATANT
standard. Adjust to whatever your evaluator expects.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from atant_adapter.adapter import ATANTAdapter
from atant_adapter.interfaces import Query, Turn
from atant_adapter.storage import InMemoryBackend


class TurnPayload(BaseModel):
    story_id: str
    turn_index: int
    speaker: str
    text: str
    metadata: dict = Field(default_factory=dict)


class QueryPayload(BaseModel):
    story_id: str
    question_id: str
    text: str
    question_type: str = "factual"
    metadata: dict = Field(default_factory=dict)


class ResetPayload(BaseModel):
    story_id: str | None = None


adapter: ATANTAdapter | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global adapter
    adapter = ATANTAdapter(InMemoryBackend())
    yield


app = FastAPI(
    title="ATANT Adapter Template",
    version="0.1.0",
    lifespan=lifespan,
)


def _require_adapter() -> ATANTAdapter:
    if adapter is None:
        raise HTTPException(status_code=503, detail="adapter not initialized")
    return adapter


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/stats")
async def stats() -> dict:
    return await _require_adapter().stats()


@app.post("/write")
async def write(payload: TurnPayload) -> dict:
    turn = Turn(**payload.model_dump())
    facts = await _require_adapter().write_turn(turn)
    return {"facts": [{"fact_id": f.fact_id, "text": f.text} for f in facts]}


@app.post("/read")
async def read(payload: QueryPayload) -> dict:
    query = Query(**payload.model_dump())
    result = await _require_adapter().read_query(query)
    return {
        "facts": [{"fact_id": f.fact_id, "text": f.text} for f in result.facts],
        "answer_text": result.answer_text,
        "confidence": result.confidence,
    }


@app.post("/reset")
async def reset(payload: ResetPayload) -> dict:
    await _require_adapter().reset(payload.story_id)
    return {"status": "reset", "scope": payload.story_id or "all"}


def main() -> None:
    import uvicorn
    uvicorn.run("atant_adapter.server:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
