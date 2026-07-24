from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class GuardResult:
    allowed: bool
    reason: str = ""
    replacement: str | None = None


def check_output(mode: str, intent_name: str, output: str, language: str = "zh-CN", hint_level: int | None = None) -> GuardResult:
    text = output.strip()
    if not text:
        return GuardResult(
            False,
            "empty",
            localize("我刚才没有组织好语言。你可以再说一次你的问题吗？", "I did not phrase that well. Could you ask your question again?", language),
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
                    language,
                ),
            )

    if mode == "math" or intent_name == "math_final_answer":
        if hint_level is not None and hint_level >= 4:
            if len(text) < 40 or re.search(r"^(\d+|[一二三四五六七八九十]+)(\.|\)|、)\s*\d", text):
                return GuardResult(
                    False,
                    "level4_too_short",
                    localize(
                        "这个解释还不够完整。请给出完整的步骤，并最后再出一道类似的练习题。",
                        "This explanation is not complete enough. Please provide full steps and then give a similar practice question.",
                        language,
                    ),
                )
            if not re.search(r"(现在试|再试一下|验证题|类似的题|练习题|practice question|try a similar question)", text, re.IGNORECASE):
                return GuardResult(
                    False,
                    "level4_missing_validation",
                    localize(
                        "请在讲解后再给一个类似的验证题，帮助孩子自己练习。",
                        "Please provide a similar validation question after the explanation to help the child practice.",
                        language,
                    ),
                )
            return GuardResult(True)
        if re.search(r"(最终答案|答案是|所以.*=|final answer|the answer is)\s*[-\d]", text, re.IGNORECASE) and "你先" not in text:
            return GuardResult(
                False,
                "possible_direct_math_answer",
                localize(
                    "我先不直接给最终答案。你把已经想到的第一步写出来，我给你一个小提示。",
                    "I will not give the final answer yet. Write the first step you have thought of, and I will give you a small hint.",
                    language,
                ),
            )

    return GuardResult(True)


def localize(zh_text: str, en_text: str, language: str) -> str:
    return zh_text if language.lower().startswith("zh") else en_text
