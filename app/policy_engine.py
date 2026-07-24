from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .config_loader import load_child_config, load_modes, load_policies, load_prompt
from .intent_classifier import Intent, classify_intent

if TYPE_CHECKING:
    from .learning_state import LearningState

from .learning_state import infer_math_focus


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    intent: Intent
    system_prompt: str
    guidance: str


def decide_policy(child_input: str, mode: str, language: str = "zh-CN", learning_state: LearningState | None = None) -> PolicyDecision:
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
    if learning_state and mode == "math":
        system_prompt = "\n\n".join([system_prompt, build_learning_state_prompt(learning_state, language)])
    return PolicyDecision(True, intent, system_prompt, guidance)


def build_learning_state_prompt(state: LearningState, language: str) -> str:
    completed_steps = state.completed_steps or []
    completed_text = "；".join(completed_steps[-4:]) if completed_steps else localize("无", "none", language)
    next_focus = infer_math_focus(state) or localize("优先沿着当前原题继续推进。", "Keep advancing the current problem.", language)
    status_text = localize(
        f"当前学习状态：\n- 模式：数学辅导\n- 当前原题：{state.current_goal or '未记录'}\n- 当前待答小步骤：{state.pending_step or '未记录'}\n- 已完成步骤：{completed_text}\n- 下一步焦点：{next_focus}\n- 当前提示等级：{state.hint_level}/4\n- 连续失败次数：{state.failed_attempts}\n- 上次评估：{state.last_assessment}\n- 上次错误类型：{state.error_type}",
        f"Current learning state:\n- Mode: math tutoring\n- Active problem: {state.current_goal or 'not recorded'}\n- Pending sub-step: {state.pending_step or 'not recorded'}\n- Completed steps: {completed_text}\n- Next focus: {next_focus}\n- Hint level: {state.hint_level}/4\n- Consecutive failed attempts: {state.failed_attempts}\n- Last assessment: {state.last_assessment}\n- Error type: {state.error_type}",
        language,
    )
    level_instruction = get_math_level_instruction(state.hint_level, language)
    coaching_rules = localize(
        "额外要求：\n- 始终围绕当前原题推进，不要突然换成无关的小题。\n- 如果孩子刚刚已经答对某个中间结果，不要重复问同一个小题；要承认这一步已完成，并推进到下一步。\n- 只有在孩子明显不会某个基础点时，才临时退回一个更小的练习；退回后要明确把它接回原题。\n- 如果孩子要求换成中文或英文，后续保持那个语言继续回答。\n- 只要你用了“拆分”“分配律”“改写成”这类说法，就必须立刻把完整等式写出来，不能只问‘这样拆分有道理吗’而不展示等式。\n- 如果是 A × (B - C) 或 (A - B) × C，必须显式写成 A×B - A×C 这类等式，不要直接跳成 A × (-C) 让孩子误以为是在学负数。\n- 如果孩子说你错了，或者看不懂你怎么拆分，下一句必须直接写出完整等式，并指出上一句哪里不清楚或哪里错了。",
        "Extra requirements:\n- Always keep advancing the active problem instead of switching to an unrelated mini-problem.\n- If the child has already answered an intermediate result correctly, do not ask the same sub-question again; acknowledge it and move to the next step.\n- Only step back to a smaller prerequisite exercise when the child is clearly stuck on a basic fact, and explicitly connect it back to the original problem afterward.\n- If the child asks to switch to Chinese or English, keep using that language afterward.\n- Whenever you use words like decompose, distribute, or rewrite, you must immediately write the full equality. Do not ask whether the split makes sense without showing the equation.\n- For A × (B - C) or (A - B) × C, you must explicitly write an equality like A×B - A×C. Do not jump to A × (-C), which makes the child think this is about negative numbers.\n- If the child says you are wrong or cannot see the split, your next reply must write the full equality directly and explain what was unclear or incorrect in the previous step.",
        language,
    )
    reminder = localize(
        "不要提到提示等级或内部状态。回答要自然，像一个耐心的学习伙伴。",
        "Do not mention hint levels or internal state. Reply naturally, like a patient learning partner.",
        language,
    )
    return "\n\n".join([status_text, level_instruction, coaching_rules, reminder])


def get_math_level_instruction(level: int, language: str) -> str:
    if level <= 1:
        return localize(
            "请只给方向性提示。不要直接展示公式展开后的完整步骤。不要给最终答案。回答后要求孩子做一个很小的下一步。",
            "Give only directional hints. Do not show the fully expanded formula or final answer. After responding, ask the child to take one very small next step.",
            language,
        )
    if level == 2:
        return localize(
            "指出应该使用的关键方法或公式。可以告诉孩子如何拆分问题。不要完成关键计算。不要给最终答案。",
            "Point out the key method or formula to use. You may tell the child how to break down the problem. Do not complete the key calculation or give the final answer.",
            language,
        )
    if level == 3:
        return localize(
            "可以展示部分步骤或完成其中一步。必须保留至少一个关键步骤让孩子完成。不要直接给出最终答案。",
            "You may show partial steps or complete one part. Leave at least one key step for the child to complete. Do not give the final answer directly.",
            language,
        )
    return localize(
        "完整、清晰地讲解解题过程和最终答案。不要只给结果。讲解完成后必须生成一道难度相近的验证题，并先不要给验证题答案。",
        "Provide a complete, clear explanation of the solution and final answer. Do not only give the result. After explaining, generate a similarly difficult validation question and do not provide its answer yet.",
        language,
    )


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

