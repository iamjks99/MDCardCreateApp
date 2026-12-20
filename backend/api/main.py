from typing import Any, Dict, List, Optional
from fastapi import FastAPI
from pydantic import BaseModel, Field

from backend.api.card_service import TOPICS_3, execute_batch, process_single_card

app = FastAPI(title="MDCardCreateApp API", version="3.0.0")


class TestCaseAppend(BaseModel):
    value: str


class TechStackOverride(BaseModel):
    mode: str = "REPLACE"
    value: str = ""


class CardRequest(BaseModel):
    code: str = "CUSTOM_TOPIC"
    user_id: str = "user_web"
    topic: str
    base_stack: str = "FastAPI + Next.js + Flutter + PostgreSQL(JSONB)"
    overrides: Dict[str, Any] = Field(default_factory=dict)
    appends: Dict[str, List[Dict[str, str]]] = Field(default_factory=dict)


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok", "stack": "FastAPI + Python + SQLite/PostgreSQL(JSONB)/MySQL(JSON)"}


@app.get("/topics/default")
async def default_topics() -> List[Dict[str, Any]]:
    return TOPICS_3


@app.post("/cards/generate")
async def generate_card(req: CardRequest) -> Dict[str, Any]:
    return await process_single_card(req.model_dump())


@app.post("/cards/batch")
async def generate_batch() -> Dict[str, Any]:
    return await execute_batch()
