from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from .database import get_connection

ASSESSMENTS = {
    "new_question",
    "attempt",
    "correct",
    "partially_correct",
    "incorrect",
    "needs_more_help",
    "request_full_explanation",
    "unknown",
}

ACTIONS = {"more_help", "full_explanation", "reset_hint"}

NEEDS_MORE_HELP_KEYWORDS = [
    "不知道",
    "不会",
    "还是不懂",
    "没看懂",
    "再提示一下",
    "再给点提示",
    "什么意思",
]

FULL_EXPLANATION_KEYWORDS = [
    "直接告诉我",
    "直接讲解",
    "完整讲一下",
    "告诉我答案",
    "我真的不会",
]

NEW_QUESTION_KEYWORDS = ["换一道题", "下一题", "新题", "重新开始", "再来一道"]

CORRECT_HINTS = ["对", "正确", "没错", "就是", "已经", "完成"]

INCORRECT_HINTS = ["不对", "错了", "不行", "还是错", "不是"]

JSON_PROMPT = (
    "请只返回一个 JSON 对象，包含 assessment、error_type、confidence、reason 四个字段。"
    " assessment 的值必须是 new_question、attempt、correct、partially_correct、incorrect、needs_more_help、request_full_explanation 或 unknown。"
    " error_type 的值必须是 none、calculation_error、concept_error、missing_step、unit_error、unclear。"
    " confidence 取值 0 到 1。"
)


@dataclass
class LearningState:
    conversation_id: str
    mode: str = "math"
    current_goal: str = ""
    hint_level: int = 1
    failed_attempts: int = 0
    successful_attempts: int = 0
    last_assessment: str = ""
    error_type: str = ""
    status: str = "active"
    updated_at: str = ""


def clamp_hint_level(value: int) -> int:
    return max(1, min(4, value))


def default_learning_state(conversation_id: str, mode: str = "math") -> LearningState:
    return LearningState(conversation_id=conversation_id, mode=mode)


def load_learning_state(conversation_id: str, mode: str = "math") -> LearningState:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT conversation_id, mode, current_goal, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at FROM learning_states WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
    if row:
        return LearningState(
            conversation_id=row["conversation_id"],
            mode=row["mode"],
            current_goal=row["current_goal"],
            hint_level=clamp_hint_level(int(row["hint_level"])),
            failed_attempts=int(row["failed_attempts"]),
            successful_attempts=int(row["successful_attempts"]),
            last_assessment=row["last_assessment"],
            error_type=row["error_type"],
            status=row["status"],
            updated_at=row["updated_at"],
        )

    state = default_learning_state(conversation_id, mode=mode)
    save_learning_state(state)
    return state


def save_learning_state(state: LearningState) -> None:
    state.hint_level = clamp_hint_level(state.hint_level)
    with get_connection() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO learning_states (conversation_id, mode, current_goal, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (
                state.conversation_id,
                state.mode,
                state.current_goal,
                state.hint_level,
                state.failed_attempts,
                state.successful_attempts,
                state.last_assessment,
                state.error_type,
                state.status,
            ),
        )


def reset_learning_state(conversation_id: str, mode: str = "math") -> LearningState:
    state = default_learning_state(conversation_id, mode=mode)
    save_learning_state(state)
    return state


def normalize_text(text: str) -> str:
    return text.strip().lower()


def parse_json_assessment(raw_text: str) -> dict[str, Any]:
    candidate = raw_text.strip()
    match = re.search(r"(\{.*\})", candidate, re.S)
    if match:
        candidate = match.group(1)
    try:
        payload = json.loads(candidate)
    except Exception:
        return {
            "assessment": "unknown",
            "error_type": "unclear",
            "confidence": 0.0,
            "reason": "json_parse_failed",
        }
    if not isinstance(payload, dict):
        return {
            "assessment": "unknown",
            "error_type": "unclear",
            "confidence": 0.0,
            "reason": "invalid_json_structure",
        }
    assessment = payload.get("assessment")
    if assessment not in ASSESSMENTS:
        assessment = "unknown"
    error_type = payload.get("error_type")
    if error_type not in {"none", "calculation_error", "concept_error", "missing_step", "unit_error", "unclear"}:
        error_type = "unclear"
    try:
        confidence = float(payload.get("confidence", 0.0))
    except Exception:
        confidence = 0.0
    reason = str(payload.get("reason", ""))
    return {
        "assessment": assessment,
        "error_type": error_type,
        "confidence": max(0.0, min(1.0, confidence)),
        "reason": reason,
    }


async def evaluate_math_attempt(message: str, language: str = "zh-CN") -> dict[str, Any]:
    from .model_client import chat

    prompt = (
        "你是一个数学学习评估助手。孩子的输入是他们解决当前数学题的尝试。请判断这段尝试是否正确、部分正确、错误，或者是需要更多帮助。"
        " 只返回一个 JSON 对象，格式如下："
        " {\"assessment\": \"partially_correct\", \"error_type\": \"calculation_error\", \"confidence\": 0.86, \"reason\": \"拆分方法正确，但个位乘法计算错误\" }。"
        " 不要回答其他文本。"
    )
    if language.lower().startswith("zh"):
        prompt = (
            "你是一个数学学习评估助手。孩子的输入是他们解决当前数学题的尝试。请判断这段尝试是否正确、部分正确、错误，或者是需要更多帮助。"
            " 只返回一个 JSON 对象，格式如下："
            " {\"assessment\": \"partially_correct\", \"error_type\": \"calculation_error\", \"confidence\": 0.86, \"reason\": \"拆分方法正确，但个位乘法计算错误\" }。"
            " 不要回答其他文本。"
        )
    messages = [
        {"role": "system", "content": prompt},
        {
            "role": "user",
            "content": (
                "孩子的原始输入是：\n" + message + "\n\n"
                "请根据这段内容返回 JSON。"
            ),
        },
    ]
    raw = await chat(messages)
    return parse_json_assessment(raw)


async def assess_child_input(message: str, action: str | None = None, language: str = "zh-CN") -> dict[str, Any]:
    normalized = normalize_text(message)
    if action in ACTIONS:
        if action == "more_help":
            return {"assessment": "needs_more_help", "error_type": "unclear", "confidence": 1.0, "reason": "explicit_more_help"}
        if action == "full_explanation":
            return {"assessment": "request_full_explanation", "error_type": "unclear", "confidence": 1.0, "reason": "explicit_full_explanation"}
        if action == "reset_hint":
            return {"assessment": "new_question", "error_type": "unclear", "confidence": 1.0, "reason": "explicit_reset_hint"}
    if any(keyword in normalized for keyword in NEW_QUESTION_KEYWORDS):
        return {"assessment": "new_question", "error_type": "unclear", "confidence": 0.9, "reason": "new_question_expression"}
    if any(keyword in normalized for keyword in FULL_EXPLANATION_KEYWORDS):
        return {"assessment": "request_full_explanation", "error_type": "unclear", "confidence": 0.9, "reason": "full_explanation_expression"}
    if any(keyword in normalized for keyword in NEEDS_MORE_HELP_KEYWORDS):
        return {"assessment": "needs_more_help", "error_type": "unclear", "confidence": 0.9, "reason": "needs_more_help_expression"}
    if any(keyword in normalized for keyword in CORRECT_HINTS):
        return {"assessment": "correct", "error_type": "none", "confidence": 0.9, "reason": "direct_correct_hint"}
    if any(keyword in normalized for keyword in INCORRECT_HINTS):
        return {"assessment": "incorrect", "error_type": "unclear", "confidence": 0.8, "reason": "direct_incorrect_hint"}
    if re.search(r"\d||\+|\-|\*|/|×|÷|=", normalized):
        result = await evaluate_math_attempt(message, language)
        return result
    return {"assessment": "attempt", "error_type": "unclear", "confidence": 0.0, "reason": "fallback_attempt"}


def update_learning_state(
    state: LearningState,
    assessment: str,
    action: str | None = None,
    current_goal: str | None = None,
) -> LearningState:
    if current_goal is not None and current_goal.strip():
        state.current_goal = current_goal.strip()
    old_hint = state.hint_level
    if action == "more_help":
        state.hint_level = clamp_hint_level(state.hint_level + 1)
    elif action == "full_explanation":
        state.hint_level = 4
    elif action == "reset_hint":
        state.hint_level = 1
        state.failed_attempts = 0
    if assessment == "new_question":
        state.hint_level = 1
        state.failed_attempts = 0
        state.last_assessment = assessment
        state.error_type = "unclear"
        return state
    if assessment == "correct":
        state.successful_attempts += 1
        state.failed_attempts = 0
        state.hint_level = 1
        state.error_type = "none"
    elif assessment == "partially_correct":
        state.error_type = state.error_type or "unclear"
    elif assessment == "incorrect":
        if state.failed_attempts >= 1:
            state.hint_level = clamp_hint_level(state.hint_level + 1)
            state.failed_attempts = 0
        else:
            state.failed_attempts += 1
        state.error_type = state.error_type or "unclear"
    elif assessment == "needs_more_help":
        state.hint_level = clamp_hint_level(state.hint_level + 1)
        state.failed_attempts = 0
        state.error_type = "unclear"
    elif assessment == "request_full_explanation":
        state.hint_level = 4
        state.error_type = "unclear"
    state.last_assessment = assessment
    return state


def learning_state_to_dict(state: LearningState) -> dict[str, Any]:
    return {
        "conversation_id": state.conversation_id,
        "mode": state.mode,
        "hint_level": state.hint_level,
        "failed_attempts": state.failed_attempts,
        "successful_attempts": state.successful_attempts,
        "last_assessment": state.last_assessment,
        "error_type": state.error_type,
        "status": state.status,
    }
