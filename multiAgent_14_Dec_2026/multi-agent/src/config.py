from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class ReasoningConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effort: str = Field(min_length=1)


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_output_tokens: int = Field(gt=0, strict=True)
    reasoning: ReasoningConfig


class LLMConfigurations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    classifier: LLMConfig


class AgentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str = Field(min_length=1)


class AgentConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    llms: LLMConfigurations
    agents: list[AgentConfig] = Field(min_length=1)


CONFIG_PATH = Path(__file__).resolve().parent.parent / "agent_config.json"
AGENT_CONFIGURATION = AgentConfiguration.model_validate_json(
    CONFIG_PATH.read_text(encoding="utf-8")
)
