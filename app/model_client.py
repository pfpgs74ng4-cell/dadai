from __future__ import annotations

import os
from typing import Any

import httpx

from .config_loader import load_model_config


async def chat(messages: list[dict[str, str]], model: str | None = None, temperature: float | None = None) -> str:
    config = load_model_config()
    provider = active_provider(config)
    if provider.get("type") != "openai_compatible":
        raise ValueError(f"Unsupported model provider type: {provider.get('type')}")

    defaults = config.get("defaults", {})
    selected_model = model or os.getenv("DADAI_MODEL") or provider.get("model")
    if not selected_model:
        raise ValueError("No model configured")

    selected_temperature = temperature if temperature is not None else float(defaults.get("temperature", 0.4))
    timeout_seconds = float(defaults.get("timeout_seconds", 120))
    return await chat_openai_compatible(provider, messages, selected_model, selected_temperature, timeout_seconds)


def active_provider(config: dict[str, Any]) -> dict[str, Any]:
    provider_name = os.getenv("DADAI_MODEL_PROVIDER") or config.get("active_provider")
    providers = config.get("providers", {})
    provider = providers.get(provider_name)
    if not provider:
        raise ValueError(f"Model provider not found: {provider_name}")
    return provider


async def chat_openai_compatible(
    provider: dict[str, Any],
    messages: list[dict[str, str]],
    model: str,
    temperature: float,
    timeout_seconds: float,
) -> str:
    base_url = str(os.getenv("DADAI_MODEL_BASE_URL") or provider.get("base_url", "")).rstrip("/")
    if not base_url:
        raise ValueError("Model provider base_url is required")

    api_key = api_key_for(provider)
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {"model": model, "messages": messages, "temperature": temperature}
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def api_key_for(provider: dict[str, Any]) -> str:
    env_name = provider.get("api_key_env")
    if env_name and os.getenv(str(env_name)):
        api_key = str(os.getenv(str(env_name)))
    else:
        api_key = str(provider.get("api_key") or "")

    if provider.get("requires_api_key") and api_key.strip() in {"", "your-api-key"}:
        raise ValueError(f"Model API key is required. Set {provider.get('api_key_env') or 'api_key'}.")
    return api_key
