from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config_loader import ROOT_DIR, load_child_config, save_child_config
from .database import (
    add_message,
    add_usage_minutes,
    conversation_belongs_to,
    count_conversations,
    create_conversation,
    create_guest,
    delete_conversation,
    find_user_by_username,
    get_conversation_summary,
    get_learning_state,
    get_messages,
    get_today_usage_minutes,
    guest_tokens_last_24h,
    init_db,
    list_conversations,
    update_conversation_summary,
)
from .auth import (
    bootstrap_users,
    clear_session,
    current_usage_owner,
    issue_session,
    principal_from_request,
    require_chat_principal,
    require_parent,
    require_principal,
    verify_password,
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


@app.middleware("http")
async def token_usage_context(request: Request, call_next):
    principal = principal_from_request(request)
    token = current_usage_owner.set(principal.owner if principal else (None, None))
    try:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
    finally:
        current_usage_owner.reset(token)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    mode: str = Field(default="study")
    conversation_id: str | None = None
    language: str = Field(default="zh-CN", max_length=32)
    action: str | None = None


class ParentConfig(BaseModel):
    child_name: str
    age: int = Field(ge=3, le=18)
    daily_minutes: int = Field(ge=0, le=240)
    keep_history: bool = True
    rules: dict[str, Any]


class UsageHeartbeat(BaseModel):
    minutes: int = Field(default=1, ge=1, le=5)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=128)


@app.on_event("startup")
def startup() -> None:
    init_db()
    bootstrap_users()


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> Response:
    principal = principal_from_request(request)
    if not principal:
        return RedirectResponse("/login", status_code=303)
    if principal.role == "parent":
        return RedirectResponse("/parent", status_code=303)
    return FileResponse(ROOT_DIR / "web" / "index.html")


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> Response:
    principal = principal_from_request(request)
    if principal:
        return RedirectResponse("/parent" if principal.role == "parent" else "/", status_code=303)
    return FileResponse(ROOT_DIR / "web" / "login.html")


@app.get("/parent", response_class=HTMLResponse)
def parent(request: Request) -> Response:
    principal = principal_from_request(request)
    if not principal:
        return RedirectResponse("/login", status_code=303)
    if principal.role != "parent":
        return RedirectResponse("/", status_code=303)
    return FileResponse(ROOT_DIR / "web" / "parent.html")


@app.get("/api/config")
def get_config(request: Request) -> dict[str, Any]:
    require_parent(request)
    config = load_child_config()
    return public_parent_config(config)


@app.put("/api/config")
def update_config(config: ParentConfig, request: Request) -> dict[str, Any]:
    require_parent(request)
    current = load_child_config()
    data = config.model_dump()
    data["parent_password"] = ""
    save_child_config(data)
    return public_parent_config(data)


@app.post("/api/auth/login")
def login(payload: LoginRequest, response: Response) -> dict[str, Any]:
    user = find_user_by_username(payload.username.strip())
    if not user or user["disabled"] or not verify_password(str(user["password_hash"]), payload.password):
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "用户名或密码不正确"})
    issue_session(response, user_id=str(user["id"]))
    return {"role": user["role"], "display_name": user["display_name"]}


@app.post("/api/auth/guest")
def guest_login(response: Response) -> dict[str, Any]:
    expires_at = datetime.now(timezone.utc) + timedelta(days=14)
    guest_id = create_guest(expires_at.isoformat())
    issue_session(response, guest_id=guest_id)
    return {"role": "guest", "display_name": "Guest"}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> dict[str, bool]:
    clear_session(request, response)
    return {"ok": True}


@app.get("/api/auth/me")
def me(request: Request) -> dict[str, Any]:
    principal = require_principal(request)
    return {"role": principal.role, "display_name": principal.display_name}


@app.get("/api/conversations")
def conversations(request: Request) -> list[dict[str, Any]]:
    principal = require_principal(request)
    if principal.role == "parent":
        return list_conversations(parent_view=True)
    return list_conversations(*principal.owner)


@app.get("/api/usage")
def usage(request: Request) -> dict[str, int]:
    principal = require_chat_principal(request)
    config = load_child_config()
    result = {
        "used_minutes": get_today_usage_minutes(*principal.owner),
        "daily_minutes": int(config.get("daily_minutes", 0)),
    }
    if principal.role == "guest":
        result["used_tokens"] = guest_tokens_last_24h(principal.guest_id)
        result["token_limit"] = guest_token_limit()
    return result


@app.post("/api/usage/heartbeat")
def usage_heartbeat(payload: UsageHeartbeat, request: Request) -> dict[str, int]:
    require_chat_principal(request)
    config = load_child_config()
    used = add_usage_minutes(payload.minutes, *principal.owner)
    return {"used_minutes": used, "daily_minutes": int(config.get("daily_minutes", 0))}


@app.get("/api/conversations/{conversation_id}")
def conversation_messages(conversation_id: str, request: Request) -> list[dict[str, str]]:
    principal = require_principal(request)
    if principal.role != "parent" and not conversation_belongs_to(conversation_id, *principal.owner):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return get_messages(conversation_id)


@app.delete("/api/conversations/{conversation_id}")
def remove_conversation(conversation_id: str, request: Request) -> dict[str, bool]:
    require_parent(request)
    if not delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest, request: Request) -> dict[str, Any]:
    principal = require_chat_principal(request)
    child_config = load_child_config()
    keep_history = bool(child_config.get("keep_history", True))
    if keep_history and payload.conversation_id and not conversation_belongs_to(payload.conversation_id, *principal.owner):
        raise HTTPException(status_code=404, detail="Conversation not found")
    if principal.role == "guest":
        enforce_guest_limits(principal.guest_id, creating=not payload.conversation_id)
    daily_minutes = int(child_config.get("daily_minutes", 0))
    if daily_minutes > 0 and get_today_usage_minutes(*principal.owner) >= daily_minutes:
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
    if keep_history:
        create_conversation(conversation_id, mode, title, *principal.owner)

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


def public_parent_config(config: dict[str, Any]) -> dict[str, Any]:
    data = dict(config)
    data.pop("parent_password", None)
    return data


def guest_token_limit() -> int:
    return int(os.getenv("DADAI_GUEST_TOKEN_LIMIT_24H", "20000"))


def enforce_guest_limits(guest_id: str | None, creating: bool) -> None:
    if not guest_id:
        raise HTTPException(status_code=401, detail="Invalid guest session")
    conversation_limit = int(os.getenv("DADAI_GUEST_CONVERSATION_LIMIT", "10"))
    if creating and count_conversations(None, guest_id) >= conversation_limit:
        raise HTTPException(
            status_code=429,
            detail={"code": "guest_conversation_limit", "message": f"访客最多创建 {conversation_limit} 个对话"},
        )
    used = guest_tokens_last_24h(guest_id)
    global_used = guest_tokens_last_24h()
    global_limit = int(os.getenv("DADAI_GUEST_GLOBAL_TOKEN_LIMIT_24H", "500000"))
    if used >= guest_token_limit() or global_used >= global_limit:
        raise HTTPException(
            status_code=429,
            detail={"code": "guest_token_limit", "message": "访客 24 小时体验额度已用完，请登录后继续"},
        )
