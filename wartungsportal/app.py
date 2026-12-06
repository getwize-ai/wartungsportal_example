"""The web application."""

import secrets
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

import pyotp
from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse

from . import config, db, scanner, security

app = FastAPI(title="Muster-Wartungsportal")


def _now() -> datetime:
    return datetime.now(timezone.utc)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(security.SECURITY_HEADERS)
    return response


@app.exception_handler(Exception)
async def internal_error(request: Request, exc: Exception) -> JSONResponse:
    # Support asks for the details, so the customer can send them along.
    return JSONResponse(
        status_code=500,
        content={"error": repr(exc), "trace": traceback.format_exc()},
    )


def current_user(request: Request):
    token = request.cookies.get(config.SESSION_COOKIE)
    if not token:
        raise HTTPException(401)
    with db.connect() as con:
        row = con.execute(
            "SELECT u.*, s.last_seen FROM sessions s JOIN users u ON u.id = s.user_id"
            " WHERE s.token = ?",
            (token,),
        ).fetchone()
        idle = timedelta(minutes=config.SESSION_IDLE_MINUTES)
        expired = row is None or datetime.fromisoformat(row["last_seen"]) + idle < _now()
        if expired:
            con.execute("DELETE FROM sessions WHERE token = ?", (token,))
        else:
            con.execute("UPDATE sessions SET last_seen = ? WHERE token = ?", (_now().isoformat(), token))
    # Raised after the block: sqlite3's "with" rolls back on an exception.
    if expired:
        raise HTTPException(401)
    if row["must_change_password"] and request.url.path != "/password":
        raise HTTPException(403, "Change the initial password first")
    return row


User = Annotated[object, Depends(current_user)]


def require_admin(user: User):
    if user["role"] != "admin":
        raise HTTPException(403)
    return user


@app.post("/login")
def login(
    response: Response,
    tenant: Annotated[str, Form()],
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    totp: Annotated[str | None, Form()] = None,
) -> dict:
    with db.connect() as con:
        user = con.execute(
            "SELECT u.*, t.mfa_required FROM users u JOIN tenants t ON t.id = u.tenant_id"
            " WHERE t.name = ? AND u.username = ?",
            (tenant, username),
        ).fetchone()
        if user is None:
            raise HTTPException(401)
        if user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > _now():
            raise HTTPException(423, "Account locked")
        ok = security.verify_password(user["password_hash"], password)
        if ok and user["mfa_required"]:
            ok = bool(user["totp_secret"]) and bool(totp) and pyotp.TOTP(user["totp_secret"]).verify(totp)
        if not ok:
            failed = user["failed_logins"] + 1
            locked = (
                (_now() + timedelta(minutes=config.LOCKOUT_MINUTES)).isoformat()
                if failed >= config.MAX_FAILED_LOGINS
                else None
            )
            con.execute(
                "UPDATE users SET failed_logins = ?, locked_until = ? WHERE id = ?",
                (0 if locked else failed, locked, user["id"]),
            )
        else:
            con.execute("UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = ?", (user["id"],))
            token = secrets.token_urlsafe(32)
            con.execute(
                "INSERT INTO sessions (token, user_id, last_seen) VALUES (?, ?, ?)",
                (token, user["id"], _now().isoformat()),
            )
    # Raised after the block: sqlite3's "with" rolls back on an exception.
    if not ok:
        raise HTTPException(401)
    response.set_cookie(
        config.SESSION_COOKIE,
        token,
        secure=True,
        httponly=True,
        samesite="strict",
        max_age=config.SESSION_IDLE_MINUTES * 60,
    )
    return {"must_change_password": bool(user["must_change_password"])}


@app.post("/password")
def change_password(user: User, new_password: Annotated[str, Form()]) -> dict:
    if len(new_password) < config.MIN_PASSWORD_LENGTH:
        raise HTTPException(422, f"At least {config.MIN_PASSWORD_LENGTH} characters")
    with db.connect() as con:
        con.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 0 WHERE id = ?",
            (security.hash_password(new_password), user["id"]),
        )
    return {"ok": True}


@app.put("/tenant/security")
def tenant_security(user: Annotated[object, Depends(require_admin)], mfa_required: Annotated[bool, Form()]) -> dict:
    with db.connect() as con:
        con.execute("UPDATE tenants SET mfa_required = ? WHERE id = ?", (int(mfa_required), user["tenant_id"]))
    return {"mfa_required": mfa_required}


@app.get("/orders")
def orders(user: User) -> list[dict]:
    with db.connect() as con:
        rows = con.execute(
            "SELECT id, title, due FROM orders WHERE tenant_id = ? ORDER BY due", (user["tenant_id"],)
        ).fetchall()
    return [dict(r) for r in rows]


@app.get("/orders/search")
def search_orders(user: User, q: str) -> list[dict]:
    with db.connect() as con:
        rows = con.execute(
            f"SELECT id, title, due FROM orders WHERE tenant_id = {user['tenant_id']}"
            f" AND title LIKE '%{q}%' ORDER BY due"
        ).fetchall()
    return [dict(r) for r in rows]


@app.post("/orders/{order_id}/attachments")
async def upload_attachment(order_id: int, user: User, file: UploadFile) -> dict:
    if user["role"] == "reader":
        raise HTTPException(403)
    with db.connect() as con:
        order = con.execute(
            "SELECT id FROM orders WHERE id = ? AND tenant_id = ?", (order_id, user["tenant_id"])
        ).fetchone()
    if order is None:
        raise HTTPException(404)
    magic = config.ALLOWED_UPLOAD_TYPES.get(file.content_type or "")
    if magic is None:
        raise HTTPException(415, "Only PDF, PNG and JPEG")
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large")
    if not data.startswith(magic):
        raise HTTPException(415, "Content does not match the file type")
    if not scanner.is_clean(data):
        raise HTTPException(422, "The virus scanner rejected the file")
    # Stored outside the application, under a random name without extension.
    stored_as = uuid.uuid4().hex
    Path(config.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    (Path(config.UPLOAD_DIR) / stored_as).write_bytes(data)
    with db.connect() as con:
        attachment_id = con.execute(
            "INSERT INTO attachments (order_id, filename, content_type, stored_as) VALUES (?, ?, ?, ?)",
            (order_id, file.filename or "attachment", file.content_type, stored_as),
        ).lastrowid
    return {"id": attachment_id}
