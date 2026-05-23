import json
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from scrapper_agent.config import Settings

T = TypeVar("T", bound=BaseModel)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


class LLMClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider = settings.llm_provider.lower()
        self.model = settings.llm_model

    def complete_json(self, system: str, user: str, schema: type[T]) -> T:
        if self.provider == "anthropic":
            return self._anthropic(system, user, schema)
        return self._openai(system, user, schema)

    def _openai(self, system: str, user: str, schema: type[T]) -> T:
        from openai import OpenAI

        client = OpenAI(api_key=self.settings.openai_api_key)
        try:
            response = client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                response_format=schema,
            )
            parsed = response.choices[0].message.parsed
            if parsed is not None:
                return parsed
        except Exception:
            pass

        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system + "\nRespond with valid JSON only."},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        return schema.model_validate(json.loads(content))

    def _anthropic(self, system: str, user: str, schema: type[T]) -> T:
        from anthropic import Anthropic

        client = Anthropic(api_key=self.settings.anthropic_api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system + "\n\nRespond with valid JSON only matching the requested schema.",
            messages=[{"role": "user", "content": user}],
        )
        text = response.content[0].text
        data = json.loads(text)
        return schema.model_validate(data)
