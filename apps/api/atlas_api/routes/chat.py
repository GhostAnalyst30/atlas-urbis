"""Atlas AI — preguntas ancladas al pulso y al último impacto."""

from __future__ import annotations

from atlas_llm.assistant import answer
from fastapi import APIRouter
from pydantic import BaseModel, Field

from atlas_api.simulation_store import LAST_NARRATIVE

router = APIRouter(prefix="/api/chat", tags=["atlas-ai"])


class ChatIn(BaseModel):
    message: str
    road_id: str | None = None


class ChatOut(BaseModel):
    reply: str
    tool: str | None = None
    data: dict = Field(default_factory=dict)
    grounded: bool = True
    llm: bool = False


@router.post("", response_model=ChatOut)
def chat(body: ChatIn):
    return answer(body.message, road_id=body.road_id, last_impact=LAST_NARRATIVE)
