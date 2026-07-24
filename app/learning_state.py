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
    "看不到你怎么拆分",
    "看不到怎么拆分",
    "看不懂你怎么拆",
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
    pending_step: str = ""
    completed_steps: list[str] | None = None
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
    return LearningState(conversation_id=conversation_id, mode=mode, completed_steps=[])


def load_learning_state(conversation_id: str, mode: str = "math") -> LearningState:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT conversation_id, mode, current_goal, pending_step, completed_steps, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at FROM learning_states WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
    if row:
        return LearningState(
            conversation_id=row["conversation_id"],
            mode=row["mode"],
            current_goal=row["current_goal"],
            pending_step=row["pending_step"],
            completed_steps=parse_completed_steps(row["completed_steps"]),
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
    completed_steps = json.dumps((state.completed_steps or [])[-6:], ensure_ascii=False)
    with get_connection() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO learning_states (conversation_id, mode, current_goal, pending_step, completed_steps, hint_level, failed_attempts, successful_attempts, last_assessment, error_type, status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (
                state.conversation_id,
                state.mode,
                state.current_goal,
                state.pending_step,
                completed_steps,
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


def parse_completed_steps(raw_value: str | None) -> list[str]:
    if not raw_value:
        return []
    try:
        parsed = json.loads(raw_value)
    except Exception:
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed if str(item).strip()]


def extract_math_problem(text: str) -> str:
    match = re.search(r"(\d+)\s*([+\-*/xX×÷])\s*(\d+)", text)
    if match:
        return f"{match.group(1)} {normalize_operator(match.group(2))} {match.group(3)}"
    return ""


def extract_pending_step(text: str) -> str:
    patterns = [
        r"(\d+)\s*(?:乘以|x|X|×|\*)\s*(\d+)\s*(?:是多少|等于多少|=\s*\?)",
        r"(\d+)\s*(?:加|\+)\s*(\d+)\s*(?:是多少|等于多少|=\s*\?)",
        r"(\d+)\s*(?:减|\-)\s*(\d+)\s*(?:是多少|等于多少|=\s*\?)",
        r"(\d+)\s*(?:除以|÷|/)\s*(\d+)\s*(?:是多少|等于多少|=\s*\?)",
        r"(?:先算|先计算|再算|再计算|接下来算)\s*(\d+)\s*(?:乘以|x|X|×|\*)\s*(\d+)",
        r"(?:先算|先计算|再算|再计算|接下来算)\s*(\d+)\s*(?:加|\+)\s*(\d+)",
        r"(?:先算|先计算|再算|再计算|接下来算)\s*(\d+)\s*(?:减|\-)\s*(\d+)",
        r"(?:先算|先计算|再算|再计算|接下来算)\s*(\d+)\s*(?:除以|÷|/)\s*(\d+)",
    ]
    for pattern in patterns:
        matches = re.findall(pattern, text)
        if matches:
            left, right = matches[-1]
            if "乘以" in pattern or "×" in pattern or "x" in pattern or "X" in pattern or "\\*" in pattern:
                operator = "×"
            elif "加" in pattern or "\\+" in pattern:
                operator = "+"
            elif "减" in pattern or "\\-" in pattern:
                operator = "-"
            else:
                operator = "÷"
            return f"{left} {operator} {right}"
    return extract_math_problem(text)


def extract_numeric_answer(text: str) -> str:
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return match.group(0) if match else text.strip()


def normalize_operator(operator: str) -> str:
    if operator in {"x", "X", "*"}:
        return "×"
    if operator == "/":
        return "÷"
    return operator


def update_completed_steps(state: LearningState, child_message: str, assessment: str) -> LearningState:
    if not state.pending_step or assessment not in {"correct", "partially_correct"}:
        return state
    answer = extract_numeric_answer(child_message)
    if not answer:
        return state
    step = f"{state.pending_step} = {answer}"
    completed_steps = state.completed_steps or []
    if step not in completed_steps:
        completed_steps.append(step)
    state.completed_steps = completed_steps[-6:]
    state.pending_step = ""
    return state


def infer_math_focus(state: LearningState) -> str:
    if state.pending_step:
        return describe_step_focus(state.pending_step, state.current_goal)

    problem = extract_math_problem(state.current_goal)
    if not problem:
        return ""

    parsed = parse_binary_problem(problem)
    if not parsed:
        return ""

    left, operator, right = parsed
    if operator == "×":
        if min(left, right) < 10:
            return infer_single_digit_multiplication_focus(left, right, len(state.completed_steps or []))
        if has_trailing_zero(left) or has_trailing_zero(right) or is_near_round_number(left) or is_near_round_number(right):
            return infer_near_round_multiplication_focus(left, right)
        return "优先把一个乘数拆成几部分，再按分配律逐步计算，不要随便跳回无关的小乘法。"
    if operator in {"+", "-"}:
        return "先从个位开始，再看十位和百位，注意是否需要进位或退位。"
    if operator == "÷":
        return "先判断能不能拆成更容易心算的部分，再一步一步算。"
    return ""


def describe_step_focus(step: str, current_goal: str) -> str:
    parsed_step = parse_binary_problem(step)
    if not parsed_step:
        return f"下一步先完成这个小步骤：{step}。"
    left, operator, right = parsed_step
    if operator == "×":
        problem = parse_binary_problem(extract_math_problem(current_goal))
        if problem and min(problem[0], problem[2]) < 10:
            multiplier = problem[2] if problem[2] < 10 else problem[0]
            multiplicand = problem[0] if problem[2] < 10 else problem[2]
            digit = left if right == multiplier else right
            place_name = infer_place_name(multiplicand, digit, len(re.findall(str(digit), str(multiplicand))))
            if place_name:
                return f"下一步先完成 {place_name} 这一位：{step}。"
        return f"下一步先完成这个乘法小步骤：{step}。"
    return f"下一步先完成这个小步骤：{step}。"


def parse_binary_problem(text: str) -> tuple[int, str, int] | None:
    match = re.search(r"(\d+)\s*([+\-×÷])\s*(\d+)", text)
    if not match:
        return None
    return int(match.group(1)), match.group(2), int(match.group(3))


def infer_single_digit_multiplication_focus(left: int, right: int, completed_count: int) -> str:
    multiplier = right if right < 10 else left
    multiplicand = left if right < 10 else right
    digits = list(reversed(str(multiplicand)))
    place_names = ["个位", "十位", "百位", "千位", "万位"]
    index = min(completed_count, len(digits) - 1)
    digit = digits[index]
    place_name = place_names[index] if index < len(place_names) else f"第 {index + 1} 位"
    return f"下一步优先算 {place_name}：{digit} × {multiplier}。"


def infer_near_round_multiplication_focus(left: int, right: int) -> str:
    preferred = choose_near_round_operand(left, right)
    other = right if preferred == left else left
    base, delta = near_round_split(preferred)
    if delta == 0:
        return f"下一步先把 {preferred} 和 {other} 的乘法按分配律拆开，再逐步计算。"
    sign = "-" if delta < 0 else "+"
    delta_abs = abs(delta)
    return (
        f"下一步请先把等式明确写出来：{preferred} × {other} = ({base} {sign} {delta_abs}) × {other} = {base} × {other} {sign} {delta_abs} × {other}。"
        " 先把这个等式写清楚，再继续算。"
    )


def choose_near_round_operand(left: int, right: int) -> int:
    left_score = near_round_distance(left)
    right_score = near_round_distance(right)
    if left_score > 0 and right_score == 0:
        return left
    if right_score > 0 and left_score == 0:
        return right
    return left if left_score <= right_score else right


def near_round_split(value: int) -> tuple[int, int]:
    base = nearest_round_base(value)
    return base, value - base


def nearest_round_base(value: int) -> int:
    candidates = []
    for unit in (10, 100, 1000):
        lower = (value // unit) * unit
        upper = lower + unit
        candidates.extend([lower, upper])
    candidates = [candidate for candidate in candidates if candidate > 0]
    return min(candidates, key=lambda candidate: abs(candidate - value))


def near_round_distance(value: int) -> int:
    base = nearest_round_base(value)
    return abs(base - value)


def infer_place_name(number: int, digit: int, duplicate_count: int) -> str:
    digits = list(reversed(str(number)))
    place_names = ["个位", "十位", "百位", "千位", "万位"]
    for index, value in enumerate(digits):
        if int(value) == digit:
            return place_names[index] if index < len(place_names) else f"第 {index + 1} 位"
    return ""


def has_trailing_zero(value: int) -> bool:
    return value % 10 == 0


def is_near_round_number(value: int) -> bool:
    remainder = value % 10
    return remainder in {1, 2, 8, 9}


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
    child_message: str | None = None,
) -> LearningState:
    state.completed_steps = state.completed_steps or []
    if current_goal is not None and current_goal.strip():
        state.current_goal = current_goal.strip()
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
        state.pending_step = ""
        state.completed_steps = []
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
    if child_message:
        state = update_completed_steps(state, child_message, assessment)
    return state


def learning_state_to_dict(state: LearningState) -> dict[str, Any]:
    return {
        "conversation_id": state.conversation_id,
        "mode": state.mode,
        "current_goal": state.current_goal,
        "pending_step": state.pending_step,
        "completed_steps": state.completed_steps or [],
        "hint_level": state.hint_level,
        "failed_attempts": state.failed_attempts,
        "successful_attempts": state.successful_attempts,
        "last_assessment": state.last_assessment,
        "error_type": state.error_type,
        "status": state.status,
    }
