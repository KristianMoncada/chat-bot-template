"""The "brain": send the conversation to Gemini and let it use tools."""

import os
from typing import Any

from google import genai
from google.genai import types

# Can be overridden per client in .env via AGENT_MODEL.
DEFAULT_MODEL = "gemini-3.5-flash-lite"

_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        # Automatically reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment.
        _client = genai.Client()
    return _client


def run_agent(
    system_prompt: str,
    history: list[types.Content],
    tools: list[Any],
) -> tuple[str, list[types.Content]]:
    """Run one turn of the conversation with automatic tool execution.

    Args:
        system_prompt: Business rules and instructions for the assistant.
        history: Prior google.genai.types.Content turns, ending with the latest user turn.
        tools: Plain typed Python callables (docstrings + type hints define the schema).

    Returns:
        (reply_text, updated_history).
    """
    model = os.getenv("AGENT_MODEL", DEFAULT_MODEL)
    max_calls = int(os.getenv("AGENT_MAX_TOOL_CALLS", "8"))

    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        tools=tools,
        max_output_tokens=2000,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            disable=False,
            maximum_remote_calls=max_calls,
        ),
    )

    response = get_client().models.generate_content(
        model=model,
        contents=history,
        config=config,
    )

    reply = (response.text or "").strip()
    if not reply:
        return "Sorry, could you say that another way?", history

    # Preserve the latest user turn and the model's final reply in session history.
    updated_history = list(history)
    updated_history.append(
        types.Content(role="model", parts=[types.Part.from_text(text=reply)])
    )
    return reply, updated_history
