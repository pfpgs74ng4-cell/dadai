from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reason: str = ""
    replacement: str | None = None


def check_output(
    mode: str,
    intent_name: str,
    output: str,
    language: str = "zh-CN",
    hint_level: int | None = None,
    source_text: str | None = None,
    completed_steps: list[str] | None = None,
) -> GuardResult:
    text = output.strip()
    effective_language = detect_response_language(text, language)
    if not text:
        return GuardResult(
            False,
            "empty",
            localize("我刚才没有组织好语言。你可以再说一次你的问题吗？", "I did not phrase that well. Could you ask your question again?", effective_language),
        )

    if mode == "writing" or intent_name == "writing_direct_generation":
        paragraph_count = len([part for part in re.split(r"\n\s*\n", text) if len(part.strip()) > 30])
        has_full_essay_markers = bool(re.search(r"(第一段|第二段|结尾|我的妈妈|题目[:：]|introduction|conclusion|title[:：])", text, re.IGNORECASE))
        if len(text) > 650 and (paragraph_count >= 3 or has_full_essay_markers):
            return GuardResult(
                False,
                "possible_full_essay",
                localize(
                    "我不能替你写完整作文，但可以帮你搭提纲。先告诉我：这件事发生在什么时候？",
                    "I cannot write the full essay for you, but I can help make an outline. First tell me: when did this happen?",
                        effective_language,
                ),
            )

    if mode == "math" or intent_name == "math_final_answer":
        if hint_level is not None and hint_level >= 4:
            similar_problem_prompt = build_similar_problem_prompt(source_text, effective_language, completed_steps)
            if response_is_still_guiding_current_problem(text):
                return GuardResult(True)
            if len(text) < 40 or re.search(r"^(\d+|[一二三四五六七八九十]+)(\.|\)|、)\s*\d", text):
                return GuardResult(
                    False,
                    "level4_too_short",
                    localize(
                        "我把这道题再讲完整一点：先一步一步写清楚怎么算，再用同样的方法试一题相似的练习。",
                        "Let me explain this more fully: we should write out the steps clearly, then try a similar practice problem using the same method.",
                        effective_language,
                    )
                    + similar_problem_prompt,
                )
            if looks_like_completed_math_explanation(text) and not re.search(r"(现在试|再试一下|验证题|类似的题|练习题|practice question|try a similar question)", text, re.IGNORECASE):
                return GuardResult(
                    False,
                    "level4_missing_validation",
                    text
                    + similar_problem_prompt,
                )
            return GuardResult(True)
        if re.search(r"(最终答案|答案是|所以.*=|final answer|the answer is)\s*[-\d]", text, re.IGNORECASE) and "你先" not in text:
            return GuardResult(
                False,
                "possible_direct_math_answer",
                localize(
                    "我先不直接给最终答案。你把已经想到的第一步写出来，我给你一个小提示。",
                    "I will not give the final answer yet. Write the first step you have thought of, and I will give you a small hint.",
                    effective_language,
                ),
            )

    return GuardResult(True)


def localize(zh_text: str, en_text: str, language: str) -> str:
    return zh_text if language.lower().startswith("zh") else en_text


def detect_response_language(text: str, fallback_language: str) -> str:
    if re.search(r"[\u4e00-\u9fff]", text):
        return "zh-CN"
    return fallback_language


def looks_like_completed_math_explanation(text: str) -> bool:
    has_step_markers = bool(re.search(r"(=|所以|因此|最后|得出|关键是|拆成|可以写成|=\s*\d|therefore|so|finally|can be written as)", text, re.IGNORECASE))
    has_result = bool(re.search(r"(答案是|结果是|等于\s*\d|=\s*\d|the answer is|equals\s*\d)", text, re.IGNORECASE))
    return has_step_markers or has_result


def response_is_still_guiding_current_problem(text: str) -> bool:
    return bool(
        re.search(
            r"(你能告诉我|你试着|先算|先试|接下来|下一步|第二部分|第三部分|先不要|我们先看|你觉得.*怎么算|what do you get|can you tell me|next step|try computing)",
            text,
            re.IGNORECASE,
        )
    )


def build_similar_problem_prompt(source_text: str | None, language: str, completed_steps: list[str] | None = None) -> str:
    problem = build_similar_problem(source_text, completed_steps)
    if language.lower().startswith("zh"):
        return f"\n\n现在再试一道类似的小题：{problem}。你可以先用刚才同样的方法试试看。"
    return f"\n\nNow try a similar problem: {problem}. You can try using the same method as before."


def build_similar_problem(source_text: str | None, completed_steps: list[str] | None = None) -> str:
    if not source_text:
        return "18 × 4"

    match = re.search(r"(\d+)\s*([+\-*/xX×÷])\s*(\d+)", source_text)
    if not match:
        return "18 × 4"

    left = int(match.group(1))
    operator = normalize_operator(match.group(2))
    right = int(match.group(3))
    similar_left, similar_right = tweak_problem(left, right, operator, completed_steps or [])
    if similar_left == left:
        similar_left += 1
    if similar_right == right:
        similar_right = similar_right + 1 if similar_right < 9 else similar_right - 1
    return f"{similar_left} {operator} {similar_right}"


def tweak_problem(left: int, right: int, operator: str, completed_steps: list[str]) -> tuple[int, int]:
    if operator == "×":
        if min(left, right) < 10:
            return tweak_single_digit_multiplication(left, right, completed_steps)
        if has_trailing_zero(left) or has_trailing_zero(right):
            return keep_large_multiplication_shape(left, right)
        if is_near_round_number(left) or is_near_round_number(right):
            return keep_near_round_shape(left, right)
    return tweak_number(left), tweak_number(right)


def tweak_single_digit_multiplication(left: int, right: int, completed_steps: list[str]) -> tuple[int, int]:
    multiplier = right if right < 10 else left
    multiplicand = left if right < 10 else right
    practiced = len(completed_steps)
    if multiplicand < 30 and practiced >= 1:
        multiplicand += 10
    else:
        multiplicand = tweak_number(multiplicand)
    multiplier = multiplier + 1 if multiplier < 9 else multiplier - 1
    return (multiplicand, multiplier) if right < 10 else (multiplier, multiplicand)


def keep_large_multiplication_shape(left: int, right: int) -> tuple[int, int]:
    adjusted_left = left - 1 if left % 10 in {8, 9} else left + 1
    adjusted_right = right - 10 if right >= 100 else right + 10
    return adjusted_left, adjusted_right


def keep_near_round_shape(left: int, right: int) -> tuple[int, int]:
    adjusted_left = left - 10 if left > 100 else left - 1
    adjusted_right = right + 1 if right < 10 else right - 1
    return adjusted_left, adjusted_right


def tweak_number(value: int) -> int:
    if value < 10:
        return value + 1 if value < 9 else value - 1
    if value % 10 == 0:
        return value - 10 if value >= 20 else value + 10
    return value - 1


def normalize_operator(operator: str) -> str:
    if operator in {"x", "X", "*"}:
        return "×"
    if operator == "/":
        return "÷"
    return operator


def has_trailing_zero(value: int) -> bool:
    return value % 10 == 0


def is_near_round_number(value: int) -> bool:
    remainder = value % 10
    return remainder in {1, 2, 8, 9}
