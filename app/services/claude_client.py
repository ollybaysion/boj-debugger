from typing import AsyncIterator

import anthropic

from app.config import settings
from app.services.prompt_builder import SYSTEM_PROMPT


def _get_model(model_key: str) -> str:
    models = {
        "sonnet": "claude-sonnet-4-5-20250929",
        "haiku": "claude-haiku-4-5-20251001",
    }
    return models.get(model_key, settings.claude_model)


async def stream_analysis(
    user_prompt: str,
    model_key: str = "sonnet",
) -> AsyncIterator[str]:
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    model = _get_model(model_key)

    async with client.messages.stream(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        async for text in stream.text_stream:
            yield text
