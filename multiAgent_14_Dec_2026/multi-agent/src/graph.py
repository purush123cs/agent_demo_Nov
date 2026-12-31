from pathlib import Path
from typing import Any, NotRequired, TypedDict
from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

from src.classifier import identify_worker_agent
from src.current_weather import get_current_weather


load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class ApplicationState(TypedDict):
    message: str
    agent_name: NotRequired[str | None]
    weather_report: NotRequired[str]


def classify_request(state: ApplicationState) -> ApplicationState:
    agent_name = identify_worker_agent(state["message"])
    return {"message": state["message"], "agent_name": agent_name}


async def current_weather_assistant(state: ApplicationState) -> ApplicationState:
    weather_report = await get_current_weather(state["message"])
    return {**state, "weather_report": weather_report}


def route_after_classification(state: ApplicationState) -> str:
    if state.get("agent_name") == "CurrentWeatherAssistant":
        return "current_weather_assistant"
    return END


builder = StateGraph(ApplicationState)
builder.add_node("classify_request", classify_request)
builder.add_node("current_weather_assistant", current_weather_assistant)
builder.add_edge(START, "classify_request")
builder.add_conditional_edges(
    "classify_request",
    route_after_classification,
    {
        "current_weather_assistant": "current_weather_assistant",
        END: END,
    },
)
chat_graph = builder.compile()
