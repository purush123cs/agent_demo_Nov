import logging
import os
from pydantic import BaseModel, Field
from langchain.chat_models import init_chat_model

from src.config import AGENT_CONFIGURATION
from src.prompts import load_prompt

logger = logging.getLogger("uvicorn.error")


class AgentSelection(BaseModel):
    agent_name: str | None = Field(
        description="The exact name of the matching agent, or null if none matches."
    )


def identify_worker_agent(message: str) -> str:
    settings = AGENT_CONFIGURATION.llms.classifier
    provider = os.environ.get(settings.model_provider, "").strip()
    model = os.environ.get(settings.model_deployment_name, "").strip()
    if not provider or not model:
        raise ValueError(
            f"Set {settings.model_provider} and {settings.model_deployment_name}."
        )    
    classifier = init_chat_model(
        model=model,
        model_provider=provider,
        max_tokens=settings.max_output_tokens,
        reasoning=settings.reasoning.model_dump(),
    ).with_structured_output(AgentSelection, include_raw=True)
    result = classifier.invoke(
        [
            ("system", load_prompt(settings.system_message).replace(
                "{available_agents}", AGENT_CONFIGURATION.model_dump_json(include={"agents"})
            )),
            ("human", message),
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
    return selection.agent_name
    
