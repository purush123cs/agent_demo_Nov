from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel
from src.trace_config import configure_tracing
from src.graph import chat_graph

configure_tracing()


app = FastAPI()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str | None = None


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    result = await chat_graph.ainvoke({"message": request.message})
    return ChatResponse(
        response=result.get("weather_report"),
    )
