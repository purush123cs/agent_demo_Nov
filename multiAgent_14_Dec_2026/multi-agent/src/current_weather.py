from typing import Any
import httpx
import os
from langchain.chat_models import init_chat_model
from pydantic import BaseModel, Field

from src.config import AGENT_CONFIGURATION
from src.prompts import load_prompt


class CityExtraction(BaseModel):
    city_name: str | None = Field(
        description="The city mentioned in the user's input, or null if none is identified."
    )


async def get_current_weather(user_input: str) -> str:
    extraction = await extract_city(user_input)
    city = extraction.city_name
    if not city or not city.strip():
        raise ValueError("No city was identified in the user's input.")

    location = await search_location(city.strip())
    weather_details = await get_weather_details(
        latitude=location["latitude"],
        longitude=location["longitude"],
    )
    return await convert_weather_details_to_natural_language(weather_details)


async def extract_city(user_input: str) -> CityExtraction:
    settings = AGENT_CONFIGURATION.llms.current_weather_text_to_structured_output_resolver
    provider = os.environ.get(settings.model_provider, "").strip()
    model = os.environ.get(settings.model_deployment_name, "").strip()
    if not provider or not model:
        raise ValueError(
            f"Set {settings.model_provider} and {settings.model_deployment_name}."
        )
    extractor = init_chat_model(
        model=model,
        model_provider=provider,
        max_tokens=settings.max_output_tokens,
        reasoning=settings.reasoning.model_dump(),
    ).with_structured_output(CityExtraction)

    return await extractor.ainvoke(
        [
            ("system", load_prompt(settings.system_message)),
            ("human", user_input),
        ]
    )


#command to run this method in a standalone way
#uv run python -c "import asyncio; from src.current_weather import search_location; print(asyncio.run(search_location('sydney')))"
async def search_location(city: str = "sydney") -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city},
        )
        response.raise_for_status()
        result = response.json()

    locations = result.get("results") if isinstance(result, dict) else None
    if not locations:
        raise ValueError(f"No location found for {city!r}.")

    location = locations[0]
    location_details = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "country": location.get("country"),
        "state": location.get("admin1"),
    }
    return location_details


async def get_weather_details(latitude: float, longitude: float) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
            },
        )
        response.raise_for_status()
        result = response.json()

    current = result.get("current") if isinstance(result, dict) else None
    if not isinstance(current, dict):
        raise ValueError("The weather API response did not include current conditions.")

    return {
        "temperature_celsius": current["temperature_2m"],
        "wind_speed_kmh": current["wind_speed_10m"],
        "relative_humidity_percent": current["relative_humidity_2m"],
    }


async def convert_weather_details_to_natural_language(
    weather_details: dict[str, Any],
) -> str:
    settings = AGENT_CONFIGURATION.llms.current_weather_json_to_natural_language_converter
    provider = os.environ.get(settings.model_provider, "").strip()
    model = os.environ.get(settings.model_deployment_name, "").strip()
    if not provider or not model:
        raise ValueError(
            f"Set {settings.model_provider} and {settings.model_deployment_name}."
        )

    converter = init_chat_model(
        model=model,
        model_provider=provider,
        max_tokens=settings.max_output_tokens,
        reasoning=settings.reasoning.model_dump(),
    )
    response = await converter.ainvoke(
        [
            ("system", load_prompt(settings.system_message)),
            ("human", str(weather_details)),
        ]
    )
    content = response.content
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = [
            block if isinstance(block, str) else block["text"]
            for block in content
            if isinstance(block, str)
            or (
                isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            )
        ]
        if text_parts:
            return "\n".join(text_parts)

    raise ValueError(
        f"The weather converter returned unsupported content type: "
        f"{type(content).__name__}."
    )