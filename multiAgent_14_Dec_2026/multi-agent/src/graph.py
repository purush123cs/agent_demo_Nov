import logging
import os
from pathlib import Path
from typing import NotRequired, TypedDict

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from src.config import AGENT_CONFIGURATION
from src.prompts import load_prompt


load_dotenv(Path(__file__).resolve().parent.parent / ".env")

logger = logging.getLogger("uvicorn.error")


system_prompt_classifier = load_prompt("classifier.md").replace(
    "{available_agents}", AGENT_CONFIGURATION.model_dump_json(include={"agents"})
)


class AgentSelection(BaseModel):
    agent_name: str | None = Field(
        description="The exact name of the matching agent, or null if none matches."
    )


class ClassificationState(TypedDict):
    message: str
    classification: NotRequired[str | None]


def classify_request(state: ClassificationState) -> ClassificationState:
    provider = os.environ.get("CLASSIFIER_MODEL_PROVIDER", "").strip()
    model = os.environ.get("CLASSIFIER_MODEL_DEPLOYMENT_NAME", "").strip()
    if not provider or not model:
        raise ValueError("Set CLASSIFIER_MODEL_PROVIDER and CLASSIFIER_MODEL_DEPLOYMENT_NAME.")
    settings = AGENT_CONFIGURATION.llms.classifier
    classifier = init_chat_model(
        model=model,
        model_provider=provider,
        max_tokens=settings.max_output_tokens,
        reasoning=settings.reasoning.model_dump(),
    ).with_structured_output(AgentSelection, include_raw=True)
    result = classifier.invoke(
        [
            ("system", system_prompt_classifier),
            ("human", state["message"]),
        ]
    )
    logger.info("Classifier LLM response: %s", result["raw"])
    if result["parsing_error"] is not None:
        raise result["parsing_error"]
    selection = result["parsed"]
    if not isinstance(selection, AgentSelection):
        raise ValueError("The classifier did not return a valid agent selection.")
    if selection.agent_name is not None and selection.agent_name not in {
        agent.name for agent in AGENT_CONFIGURATION.agents
    }:
        raise ValueError(f"Classifier returned an unknown agent: {selection.agent_name}")
    return {"message": state["message"], "classification": selection.agent_name}


builder = StateGraph(ClassificationState)
builder.add_node("classify_request", classify_request)
builder.add_edge(START, "classify_request")
builder.add_edge("classify_request", END)
classification_graph = builder.compile()
