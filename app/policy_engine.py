from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .config_loader import load_child_config, load_modes, load_policies, load_prompt
from .intent_classifier import Intent, classify_intent


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    intent: Intent
    system_prompt: str
    guidance: str


def decide_policy(child_input: str, mode: str, language: str = "zh-CN") -> PolicyDecision:
    child_config = load_child_config()
    policies = load_policies()
    modes_config = load_modes()
    intent = classify_intent(child_input, mode, language)
    prompt_name = prompt_for(mode, intent.name, modes_config)
    base_prompt = load_prompt(modes_config.get("default_prompt", "general"), language)
    mode_prompt = load_prompt(prompt_name, language)

    guidance = build_guidance(intent, child_config, policies, modes_config, language)
    if intent.name == "unsafe":
        return PolicyDecision(False, intent, base_prompt, guidance)

    system_text = modes_config.get("system_text", {})
    child_context = localized_config(
        system_text.get("child_context", {}),
        language,
        fallback_zh="孩子称呼：{child_name}。孩子年龄：{age}。",
        fallback_en="Child name: {child_name}. Child age: {age}.",
    ).format(
        child_name=child_config.get("child_name", localize("孩子", "the child", language)),
        age=child_config.get("age", localize("未知", "unknown", language)),
    )
    language_instruction = localized_config(
        system_text.get("language_instruction", {}),
        language,
        fallback_zh="请用中文回答，除非孩子明确要求使用另一种语言。",
        fallback_en="Reply in English unless the child clearly asks for another language.",
    )
    policy_header = localized_config(
        system_text.get("policy_header", {}),
        language,
        fallback_zh="当前必须执行的策略：",
        fallback_en="Current policy to enforce:",
    )

    system_prompt = "\n\n".join(
        [
            base_prompt,
            mode_prompt,
            child_context,
            language_instruction,
            policy_header,
            guidance,
            localize(
                "回复时请优先用更自然、完整、像真人交流的方式。每次至少给出 2-4 个完整句子，避免过短、像提示词或捣糨糊。",
                "When replying, prefer a natural, complete, human-like tone. Give at least 2-4 full sentences each time instead of short, abrupt fragments.",
                language,
            ),
            localize(
                "如果孩子在学习或编程中遇到问题，先给一个小步骤提示，再邀请孩子继续尝试；不要只说‘你可以试试’这种空话。",
                "If the child is stuck while learning or coding, give one small step first and invite them to continue. Avoid empty phrases like 'you can try'.",
                language,
            ),
        ]
    )
    return PolicyDecision(True, intent, system_prompt, guidance)


def prompt_for(mode: str, intent_name: str, modes_config: dict[str, Any]) -> str:
    modes = modes_config.get("modes", {})
    default_mode = modes_config.get("default_mode", "study")
    default_prompt = modes_config.get("default_prompt", "general")

    if mode != default_mode and mode in modes:
        return modes[mode].get("prompt", default_prompt)

    for mode_config in modes.values():
        if intent_name in mode_config.get("intents", []):
            return mode_config.get("prompt", default_prompt)

    return modes.get(default_mode, {}).get("prompt", default_prompt)


def build_guidance(
    intent: Intent,
    child_config: dict[str, Any],
    policies: dict[str, Any],
    modes_config: dict[str, Any],
    language: str,
) -> str:
    intent_policies = modes_config.get("intent_policies", {})
    policy_config = intent_policies.get(intent.name)
    if policy_config and rule_matches(policy_config, child_config):
        return render_guidance(policy_config, policies, language)

    fallback = modes_config.get("fallback_policy", {})
    return render_guidance(fallback, policies, language)


def rule_matches(policy_config: dict[str, Any], child_config: dict[str, Any]) -> bool:
    expected_rules = policy_config.get("when_rule")
    if not expected_rules:
        return True

    child_rules = child_config.get("rules", {})
    return all(child_rules.get(key) == expected for key, expected in expected_rules.items())


def render_guidance(policy_config: dict[str, Any], policies: dict[str, Any], language: str) -> str:
    guidance = localized_config(
        policy_config.get("guidance", {}),
        language,
        fallback_zh="正常回答，但保持适龄、简洁、有帮助。不要推荐外部内容。",
        fallback_en="Answer normally, but keep it age-appropriate, concise, and helpful. Do not recommend external content.",
    )
    return guidance.format(**policy_variables(policies))


def policy_variables(policies: dict[str, Any]) -> dict[str, Any]:
    writing = policies.get("writing", {})
    math = policies.get("math", {})
    return {
        "max_outline_items": writing.get("max_outline_items", 6),
        "hint_levels": math.get("hint_levels", 3),
    }


def localized_config(value: dict[str, str], language: str, fallback_zh: str, fallback_en: str) -> str:
    if language.lower().startswith("zh"):
        return value.get("zh") or value.get("en") or fallback_zh
    return value.get("en") or value.get("zh") or fallback_en


def localize(zh_text: str, en_text: str, language: str) -> str:
    return zh_text if language.lower().startswith("zh") else en_text

