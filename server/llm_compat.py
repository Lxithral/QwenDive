"""Request helpers for self-hosted vLLM or a hosted OpenAI-compatible API."""
from __future__ import annotations

from typing import Any

VLLM_STYLE = "vllm"
OPENAI_STYLE = "openai"
DEEPSEEK_STYLE = "deepseek"


def build_auth_headers(api_key: str) -> dict[str, str]:
    """Return a bearer auth header when an API key is configured."""
    key = (api_key or "").strip()
    return {"Authorization": f"Bearer {key}"} if key else {}


def adapt_chat_payload(payload: dict[str, Any], api_style: str) -> dict[str, Any]:
    """Shape a vLLM chat request for a hosted OpenAI-compatible endpoint.

    vLLM disables thinking through ``chat_template_kwargs``. Hosted APIs such
    as Qwen Cloud take a top-level ``enable_thinking`` flag instead, DeepSeek
    models take ``reasoning_effort: "none"``, and their JSON Schema mode is
    documented with ``strict: true``.
    """
    style = (api_style or VLLM_STYLE).strip().lower()
    if style == VLLM_STYLE:
        return payload

    adapted = dict(payload)
    adapted.pop("chat_template_kwargs", None)
    if style == DEEPSEEK_STYLE:
        adapted.pop("enable_thinking", None)
        adapted["reasoning_effort"] = "none"
    else:
        adapted.pop("reasoning_effort", None)
        adapted["enable_thinking"] = False

    response_format = adapted.get("response_format")
    if isinstance(response_format, dict) and response_format.get("type") == "json_schema":
        json_schema = response_format.get("json_schema")
        if isinstance(json_schema, dict):
            adapted["response_format"] = {
                **response_format,
                "json_schema": {**json_schema, "strict": True},
            }
    return adapted
