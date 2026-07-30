from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config_loader import ROOT_DIR, load_child_config, save_child_config
from .database import (
    add_message,
    add_usage_minutes,
    create_conversation,
    get_conversation_summary,
    get_learning_state,
    get_messages,
    get_today_usage_minutes,
    init_db,
    list_conversations,
    update_conversation_summary,
)
from .model_client import chat
from .output_guard import check_output
from .policy_engine import decide_policy
from .learning_state import (
    assess_child_input,
    extract_math_problem,
    extract_pending_step,
    learning_state_to_dict,
    load_learning_state,
    reset_learning_state,
    save_learning_state,
    update_learning_state,
)
from .capabilities import list_capabilities
from .context_memory import build_context_messages, summarize_messages


app = FastAPI(title="Dadai", version="0.1.0")
app.mount("/static", StaticFiles(directory=ROOT_DIR / "web"), name="static")
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    mode: str = Field(default="study")
    conversation_id: str | None = None
    language: str = Field(default="zh-CN", max_length=32)
    action: str | None = None


class ParentConfig(BaseModel):
    child_name: str
    age: int = Field(ge=3, le=18)
    parent_password: str | None = Field(default=None, min_length=1, max_length=128)
    daily_minutes: int = Field(ge=0, le=240)
    keep_history: bool = True
    rules: dict[str, Any]


class UsageHeartbeat(BaseModel):
    minutes: int = Field(default=1, ge=1, le=5)


class ParentPasswordRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
def index() -> FileResponse:
    return FileResponse(ROOT_DIR / "web" / "index.html")


@app.get("/parent", response_class=HTMLResponse)
def parent() -> FileResponse:
    return FileResponse(ROOT_DIR / "web" / "parent.html")


@app.get("/api/config")
def get_config(x_dadai_parent_password: str | None = Header(default=None)) -> dict[str, Any]:
    config = load_child_config()
    require_parent_password(config, x_dadai_parent_password)
    return public_parent_config(config)


@app.put("/api/config")
def update_config(config: ParentConfig, x_dadai_parent_password: str | None = Header(default=None)) -> dict[str, Any]:
    current = load_child_config()
    require_parent_password(current, x_dadai_parent_password)
    data = config.model_dump()
    if not data.get("parent_password"):
        data["parent_password"] = current.get("parent_password", "dadai")
    save_child_config(data)
    return public_parent_config(data)


@app.post("/api/parent/verify")
def verify_parent_password(payload: ParentPasswordRequest) -> dict[str, bool]:
    require_parent_password(load_child_config(), payload.password)
    return {"ok": True}


@app.get("/api/conversations")
def conversations() -> list[dict[str, Any]]:
    return list_conversations()


@app.get("/api/usage")
def usage() -> dict[str, int]:
    config = load_child_config()
    return {
        "used_minutes": get_today_usage_minutes(),
        "daily_minutes": int(config.get("daily_minutes", 0)),
    }


@app.post("/api/usage/heartbeat")
def usage_heartbeat(payload: UsageHeartbeat) -> dict[str, int]:
    config = load_child_config()
    used = add_usage_minutes(payload.minutes)
    return {"used_minutes": used, "daily_minutes": int(config.get("daily_minutes", 0))}


@app.get("/api/conversations/{conversation_id}")
def conversation_messages(conversation_id: str) -> list[dict[str, str]]:
    return get_messages(conversation_id)


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest) -> dict[str, Any]:
    child_config = load_child_config()
    daily_minutes = int(child_config.get("daily_minutes", 0))
    if daily_minutes > 0 and get_today_usage_minutes() >= daily_minutes:
        return {
            "conversation_id": payload.conversation_id,
            "mode": payload.mode,
            "intent": "time_limit",
            "policy": localize("每日使用时长已达到上限。", "Daily time limit reached.", payload.language),
            "message": localize(
                "今天的 Dadai 时间已经用完了。可以休息一下，明天再继续。",
                "Dadai time is done for today. Take a break and come back tomorrow.",
                payload.language,
            ),
            "limited": True,
        }

    mode = payload.mode if payload.mode in {"study", "writing", "math", "coding"} else "study"
    conversation_id = payload.conversation_id or str(uuid.uuid4())
    title = payload.message[:24] or "新对话"
    keep_history = bool(child_config.get("keep_history", True))
    if keep_history:
        create_conversation(conversation_id, mode, title)

    learning_state = None
    if mode == "math":
        learning_state = load_learning_state(conversation_id, mode="math")
        assessment = await assess_child_input(payload.message, payload.action, payload.language)
        current_goal = learning_state.current_goal
        extracted_problem = extract_math_problem(payload.message)
        if extracted_problem:
            current_goal = extracted_problem
        if payload.action == "reset_hint":
            learning_state = reset_learning_state(conversation_id)
        updated_state = update_learning_state(
            learning_state,
            assessment["assessment"],
            action=payload.action,
            current_goal=current_goal,
            child_message=payload.message,
        )
        save_learning_state(updated_state)
        logger.info(
            "Learning state updated: conversation=%s assessment=%s action=%s hint=%s->%s",
            conversation_id,
            assessment["assessment"],
            payload.action,
            learning_state.hint_level,
            updated_state.hint_level,
        )
        learning_state = updated_state
        decision = decide_policy(payload.message, mode, payload.language, learning_state=learning_state)
    else:
        decision = decide_policy(payload.message, mode, payload.language)
    if not decision.allowed:
        assistant_text = localize(
            "这个话题我不能继续聊。我们可以换一个安全的问题，比如学习、故事创意或者编程小实验。",
            "I cannot continue with that topic. We can switch to something safe, like learning, story ideas, or a coding experiment.",
            payload.language,
        )
        if keep_history:
            add_message(conversation_id, "user", payload.message)
            add_message(conversation_id, "assistant", assistant_text)
        return {
            "conversation_id": conversation_id,
            "mode": mode,
            "intent": decision.intent.name,
            "policy": decision.guidance,
            "message": assistant_text,
        }

    history = get_messages(conversation_id, limit=40) if keep_history else []
    recent_history = history[-8:] if history else []
    persisted_summary = get_conversation_summary(conversation_id) if keep_history else ""
    summary_text = summarize_messages(history, existing_summary=persisted_summary, language=payload.language, max_chars=360)
    messages = build_context_messages(
        [*recent_history, {"role": "user", "content": payload.message}],
        decision.system_prompt,
        summary_text,
        max_recent_messages=6,
    )
    if keep_history:
        add_message(conversation_id, "user", payload.message)

    try:
        assistant_text = await chat(messages)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Model backend unavailable: {exc}") from exc

    guard = check_output(
        mode,
        decision.intent.name,
        assistant_text,
        payload.language,
        hint_level=(learning_state.hint_level if learning_state else None),
        source_text=(learning_state.current_goal if learning_state and learning_state.current_goal else payload.message),
        completed_steps=(learning_state.completed_steps if learning_state else None),
    )
    if not guard.allowed:
        assistant_text = guard.replacement or localize(
            "我需要换一种方式帮助你。你先告诉我你已经想到哪一步了？",
            "I should help in a different way. Tell me what step you have reached so far.",
            payload.language,
        )

    if learning_state is not None:
        learning_state.pending_step = extract_pending_step(assistant_text)
        save_learning_state(learning_state)

    if keep_history:
        add_message(conversation_id, "assistant", assistant_text)
        updated_summary = summarize_messages(
            [
                *history,
                {"role": "user", "content": payload.message},
                {"role": "assistant", "content": assistant_text},
            ],
            existing_summary=persisted_summary,
            language=payload.language,
            max_chars=360,
        )
        update_conversation_summary(conversation_id, updated_summary)
    payload_state = learning_state_to_dict(learning_state) if learning_state else None
    return {
        "conversation_id": conversation_id,
        "mode": mode,
        "intent": decision.intent.name,
        "policy": decision.guidance,
        "message": assistant_text,
        "guarded": not guard.allowed,
        "learning_state": payload_state,
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/capabilities")
def capabilities() -> dict[str, Any]:
    return list_capabilities()


def localize(zh_text: str, en_text: str, language: str) -> str:
    return zh_text if language.lower().startswith("zh") else en_text


def require_parent_password(config: dict[str, Any], password: str | None) -> None:
    expected = str(config.get("parent_password") or "")
    if expected and password != expected:
        raise HTTPException(status_code=401, detail="Invalid parent password")


def public_parent_config(config: dict[str, Any]) -> dict[str, Any]:
    data = dict(config)
    data.pop("parent_password", None)
    return data
