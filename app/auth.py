from __future__ import annotations

import hashlib
import os
import secrets
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, Request, Response

from .database import (
    create_session,
    create_user,
    delete_session,
    find_user_by_username,
    get_session_principal,
    has_parent_user,
)
from .config_loader import load_env_file

SESSION_COOKIE = "dadai_session"
SESSION_DAYS = 14
password_hasher = PasswordHasher()
current_usage_owner: ContextVar[tuple[str | None, str | None]] = ContextVar(
    "current_usage_owner", default=(None, None)
)


@dataclass(frozen=True)
class Principal:
    role: str
    user_id: str | None = None
    guest_id: str | None = None
    username: str = ""
    display_name: str = ""

    @property
    def owner(self) -> tuple[str | None, str | None]:
        return self.user_id, self.guest_id


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def bootstrap_users() -> None:
    load_env_file()
    if not has_parent_user():
        username = os.getenv("DADAI_BOOTSTRAP_ADMIN_USERNAME", "").strip()
        password = os.getenv("DADAI_BOOTSTRAP_ADMIN_PASSWORD", "")
        if username and password:
            create_user(username, hash_password(password), "parent", username)

    child_username = os.getenv("DADAI_BOOTSTRAP_CHILD_USERNAME", "").strip()
    child_pin = os.getenv("DADAI_BOOTSTRAP_CHILD_PIN", "")
    if child_username and child_pin and not find_user_by_username(child_username):
        create_user(child_username, hash_password(child_pin), "child", child_username)


def session_hash(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def issue_session(response: Response, user_id: str | None = None, guest_id: str | None = None) -> None:
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)
    create_session(session_hash(raw_token), user_id, guest_id, expires_at.isoformat())
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        secure=os.getenv("DADAI_SECURE_COOKIES", "true").lower() != "false",
        samesite="lax",
        path="/",
    )


def clear_session(request: Request, response: Response) -> None:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if raw_token:
        delete_session(session_hash(raw_token))
    response.delete_cookie(SESSION_COOKIE, path="/")


def principal_from_request(request: Request) -> Principal | None:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if not raw_token:
        return None
    row = get_session_principal(session_hash(raw_token))
    if not row:
        return None
    return Principal(
        role=str(row["role"]),
        user_id=row["user_id"],
        guest_id=row["guest_id"],
        username=str(row["username"] or ""),
        display_name=str(row["display_name"] or row["username"] or "Guest"),
    )


def require_principal(request: Request) -> Principal:
    principal = principal_from_request(request)
    if not principal:
        raise HTTPException(status_code=401, detail={"code": "authentication_required", "message": "请先登录"})
    return principal


def require_chat_principal(request: Request) -> Principal:
    principal = require_principal(request)
    if principal.role not in {"child", "guest"}:
        raise HTTPException(status_code=403, detail={"code": "chat_not_allowed", "message": "家长账号不参与聊天"})
    return principal


def require_parent(request: Request) -> Principal:
    principal = require_principal(request)
    if principal.role != "parent":
        raise HTTPException(status_code=403, detail={"code": "parent_required", "message": "需要家长权限"})
    return principal
