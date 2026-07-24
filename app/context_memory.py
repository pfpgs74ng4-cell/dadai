from __future__ import annotations

import re
from typing import Any


def summarize_messages(
    messages: list[dict[str, str]],
    existing_summary: str | None = None,
    language: str = "zh-CN",
    max_chars: int = 320,
) -> str:
    parts: list[str] = []
    if existing_summary and existing_summary.strip():
        parts.append(existing_summary.strip())

    for message in messages:
        content = clean_text(message.get("content", ""))
        if not content:
            continue
        if message.get("role") == "user":
            parts.append(f"孩子: {content}")
        elif message.get("role") == "assistant":
            parts.append(f"助手: {content}")

    if not parts:
        return ""

    summary = "；".join(parts)
    return truncate_text(summary, max_chars, language)


def build_context_messages(
    messages: list[dict[str, str]],
    system_prompt: str,
    summary: str | None = None,
    max_recent_messages: int = 8,
) -> list[dict[str, str]]:
    recent_messages = messages[-max_recent_messages:] if messages else []
    context_messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    effective_summary = summary or summarize_messages(messages, language="zh-CN", max_chars=260)
    if effective_summary and effective_summary.strip():
        context_messages.append({"role": "system", "content": f"上下文摘要（请参考，不要重复）：{effective_summary}"})
    context_messages.extend(recent_messages)
    return context_messages


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text[:260]


def truncate_text(text: str, max_chars: int, language: str = "zh-CN") -> str:
    if len(text) <= max_chars:
        return text
    if language.lower().startswith("en"):
        return text[: max_chars - 1].rstrip() + "…"
    return text[: max_chars - 1].rstrip() + "…"


