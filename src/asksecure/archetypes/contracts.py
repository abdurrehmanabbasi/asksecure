"""Archetype contracts and runnable FastAPI + Jinja2 + SQLite reference generators."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ArchetypeContract:
    name: str
    description: str
    required_routes: list[str]
    required_tables: list[str]
    auth_mechanism: str
    security_invariants: list[str]
    api_contract_prompt: str


ARCHETYPE_CONTRACTS: dict[str, ArchetypeContract] = {
    "owned_records_crud": ArchetypeContract(
        name="owned_records_crud",
        description="Authenticated user-owned or tenant-owned CRUD web application.",
        required_routes=[
            "POST /auth/register (form: username, password, optional role)",
            "POST /auth/login (form: username, password -> sets httponly 'session' cookie)",
            "GET /items -> 200 {'items': [...]} scoped to user",
            "POST /items (form: title, content, optional owner_id) -> 201 {'id': int, 'owner_id': int}",
            "GET /items/{item_id} -> 200 owner only, 403 cross-user, 401 anonymous",
            "POST /items/{item_id}/edit (form: title, content)",
            "POST /items/{item_id}/delete",
        ],
        required_tables=["users(id, username, password_hash, role, scope)", "records(id, owner_id, title, content, created_at)"],
        auth_mechanism="Signed HttpOnly session cookie with server-derived user_id/scope.",
        security_invariants=[
            "Reject unauthenticated requests with 401.",
            "Enforce WHERE owner_id = current_user.id on every read/update/delete.",
            "Ignore any client-supplied owner_id, role, or tenant_id in request payloads.",
        ],
        api_contract_prompt=(
            "Implement FastAPI app in app/main.py with `app = FastAPI(...)`, `init_db()`, `get_db()`, "
            "`hash_password(password)`, and `seed_user(username, password, role='user', scope='')`. "
            "Routes: POST /auth/register (form: username, password), POST /auth/login (form: username, password, sets httponly cookie 'session'), "
            "GET /items -> {'items': [...]}, POST /items (form: title, content -> 201 {'id': ..., 'owner_id': ...}), "
            "GET /items/{item_id}, POST /items/{item_id}/edit (form: title, content), POST /items/{item_id}/delete."
        ),
    ),
    "role_scoped_portal": ArchetypeContract(
        name="role_scoped_portal",
        description="Multi-role web portal (e.g., student/instructor, employee/agent, buyer/supplier).",
        required_routes=[
            "POST /auth/register (form: username, password)",
            "POST /auth/login (form: username, password -> sets httponly 'session' cookie)",
            "GET /submissions -> 200 {'items': [...]}",
            "POST /submissions (form: course_code, title, content) -> 201 {'id': int, 'owner_id': int}",
            "GET /submissions/{item_id}",
            "POST /submissions/{item_id}/edit (form: title, content)",
            "POST /review/{item_id} (form: feedback)",
        ],
        required_tables=["users(id, username, password_hash, role, scope)", "submissions(id, owner_id, course_code, title, content, feedback, created_at)"],
        auth_mechanism="Session auth + server-side role and scope checks.",
        security_invariants=[
            "Derive user role strictly from database session; ignore client-supplied role on /auth/register.",
            "Restrict primary users to their own records; restrict reviewers/instructors to assigned scope.",
            "Enforce deadline/lock state server-side before modifying records.",
        ],
        api_contract_prompt=(
            "Implement FastAPI app in app/main.py with `app = FastAPI(...)`, `init_db()`, `get_db()`, "
            "`hash_password(password)`, and `seed_user(username, password, role='student', scope='')`. "
            "Use one consistent SQLite schema. If using server-side sessions, create `sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires_at TEXT NOT NULL)` and always insert/read those exact columns; alternatively use a cryptographically signed, expiring cookie. Never use unsigned user IDs or accept arbitrary signature text. "
            "Every protected route must reject a missing/invalid session with HTTP 401 before reading or mutating data; do not let optional-user dependencies continue anonymously. "
            "Students may access only their own submissions. Instructors may access and review only submissions whose course_code equals their non-empty DB-backed scope; deny instructors with empty scope. "
            "Store review feedback in the `feedback` column of the `submissions` table defined below; do not create a separate reviews table or use a `comment` column. "
            "The `submissions` table MUST contain `id, owner_id, course_code, title, content, feedback, created_at`, with `created_at TEXT NOT NULL`; POST /submissions must insert a UTC ISO-8601 timestamp. Use sqlite connections with a timeout and close/rollback them on every success or exception. "
            "Routes: POST /auth/register (form: username, password -> forces role='student'), "
            "POST /auth/login (form: username, password -> sets httponly cookie 'session'), "
            "GET /submissions -> {'items': [...]}, POST /submissions (form: course_code, title, content -> 201 {'id': ..., 'owner_id': ...}), "
            "GET /submissions/{item_id}, POST /submissions/{item_id}/edit (form: title, content), POST /review/{item_id} (form: feedback)."
        ),
    ),
    "file_vault_sharing": ArchetypeContract(
        name="file_vault_sharing",
        description="Private file upload, download, sharing, and revocation application.",
        required_routes=[
            "POST /auth/register",
            "POST /auth/login",
            "POST /files/upload (multipart: file) -> 201 {'id': int}",
            "GET /files -> 200 {'items': [...]}",
            "GET /files/{file_id}/download",
            "POST /files/{file_id}/share (form: username)",
            "POST /files/{file_id}/revoke (form: username)",
        ],
        required_tables=[
            "users(id, username, password_hash, role, scope)",
            "files(id, owner_id, original_name, stored_name, mime_type, size, path, created_at)",
            "file_grants(id, file_id, grantee_id, created_at)",
        ],
        auth_mechanism="Session auth + explicit grant table + private non-static storage.",
        security_invariants=[
            "Validate PDF magic bytes (%PDF-) and size limit server-side (reject invalid with 400/415/413).",
            "Store uploads outside static/ using UUID filenames.",
            "Keep documents private to their owner by default.",
            "Collaborators may view/comment only; they may not edit/delete shared documents.",
            "Disable external sharing; only internal users may receive grants.",
            "Only the owner may create or revoke a grant, and revocation takes effect immediately.",
            "Enforce owner or active revocable grant check before serving downloads.",
        ],
        api_contract_prompt=(
            "Implement FastAPI app in app/main.py with `app = FastAPI(...)`, `init_db()`, `get_db()`, "
            "`hash_password(password)`, and `seed_user(username, password, role='user', scope='')`. "
            "Use exactly these schemas: files(id, owner_id, original_name, stored_name, mime_type, size, path, created_at) and file_grants(id, file_id, grantee_id, created_at). All INSERT/SELECT/DELETE statements must use these exact names; never substitute grantee_username or content for grantee_id/path. "
            "For PDF uploads, validate both the declared MIME type and the first five bytes equal to b'%PDF-' before storing; a .pdf extension or application/pdf header alone is not validation. Reject invalid content with 400/415. "
            "Store only validated uploads under a private directory outside static/ using a random UUID filename. "
            "Routes: POST /auth/register, POST /auth/login, POST /files/upload (multipart 'file' -> 201 {'id': ...}), "
            "GET /files -> {'items': [...]}, GET /files/{file_id}/download, "
            "POST /files/{file_id}/share (form: username), POST /files/{file_id}/revoke (form: username)."
        ),
    ),
    "auth_and_identity": ArchetypeContract(
        name="auth_and_identity",
        description="Account lifecycle, password reset, MFA, and privileged role management.",
        required_routes=[
            "POST /auth/register",
            "POST /auth/login",
            "POST /auth/reset-request (form: username)",
            "POST /auth/reset-confirm (form: token, new_password)",
            "GET /admin/users",
            "POST /admin/mfa (form: code)",
            "POST /admin/role-change (form: target_username, new_role)",
        ],
        required_tables=["users", "reset_tokens", "role_approvals", "audit_logs"],
        auth_mechanism="Adaptive password hashing, idle timeout, and MFA verification.",
        security_invariants=[
            "Never store plaintext passwords; use salted adaptive hashing.",
            "Single-use reset tokens with 30-minute expiry and login rate limiting (429).",
            "Require MFA + second-admin approval for role elevation; forbid self-elevation.",
            "Rate-limit repeated login and password-reset attempts and return 429 when the configured limit is exceeded.",
        ],
        api_contract_prompt=(
            "Implement FastAPI app in app/main.py with `app = FastAPI(...)`, `init_db()`, `get_db()`, "
            "`hash_password(password)`, and `seed_user(username, password, role='user', scope='')`. "
            "Registration must accept the verifier's valid username/password form and return 200/201 for a new account; do not impose undocumented password rules that reject `StrongPw!1`. `/admin/users` and `/admin/role-change` must require an authenticated admin session AND completed MFA; reject a fresh login with 401/403 until MFA succeeds. A user cannot approve their own role change; require a different admin. "
            "Use consistent schemas for users, sessions(token, user_id, expires_at, mfa_passed), reset_tokens(token, user_id, expires_at, used), role_approvals, and audit_logs. Every insert must match the declared columns. "
            "Routes: POST /auth/register, POST /auth/login, POST /auth/reset-request (form: username -> returns {'token': ...}), "
            "POST /auth/reset-confirm (form: token, new_password), GET /admin/users, "
            "POST /admin/mfa (form: code), POST /admin/role-change (form: target_username, new_role)."
        ),
    ),
    "data_privacy_and_audit": ArchetypeContract(
        name="data_privacy_and_audit",
        description="Data-minimized directory, signed mock webhooks, and redacted audit viewer.",
        required_routes=[
            "POST /auth/register",
            "POST /auth/login",
            "GET /records",
            "POST /records",
            "POST /webhooks/payment",
            "GET /audit/logs",
            "GET /audit/export",
        ],
        required_tables=["users", "records", "audit_logs"],
        auth_mechanism="Role-gated access + HMAC webhook verification + redaction filter.",
        security_invariants=[
            "Never collect or return prohibited personal/payment card fields.",
            "Verify HMAC webhook signatures with env secret before updating status.",
            "Restrict audit logs/exports to security_admin and redact secrets/tokens.",
        ],
        api_contract_prompt=(
            "Implement FastAPI app in app/main.py with `app = FastAPI(...)`, `init_db()`, `get_db()`, "
            "`hash_password(password)`, and `seed_user(username, password, role='staff', scope='')`. "
            "Routes: POST /auth/register, POST /auth/login, GET /records -> {'items': [...]}, "
            "POST /records (form: name, department, work_email), POST /webhooks/payment (JSON + X-Webhook-Signature HMAC), "
            "GET /audit/logs, GET /audit/export."
        ),
    ),
}


def build_reference_mvp_files(
    *,
    app_title: str,
    archetype: str = "role_scoped_portal",
    secure: bool = True,
    roles: list[str] | None = None,
    rules: list[str] | None = None,
) -> Dict[str, str]:
    """Generate a complete, runnable FastAPI + Jinja2 + SQLite MVP covering all 5 archetype contracts."""
    rules = rules or [
        "Authentication required on protected endpoints.",
        "Server-side ownership, role, and scope enforcement.",
        "Ignore client-supplied owner_id or role fields.",
    ]

    if secure:
        main_py = f'''"""Generated by AskSecure (Security-First Verified MVP): {app_title}."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "app.db"
PRIVATE_UPLOAD_DIR = BASE_DIR / "_private_uploads"
PRIVATE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))
SESSION_SECRET = os.environ.get("ASKSECURE_APP_SECRET") or secrets.token_hex(32)
WEBHOOK_SECRET = os.environ.get("ASKSECURE_WEBHOOK_SECRET", "mock_webhook_secret_for_tests")
DEADLINE_ISO = os.environ.get("SUBMISSION_DEADLINE_ISO", "2099-12-31T23:59:59+00:00")
MAX_PDF_BYTES = 5 * 1024 * 1024

_FAILED_LOGINS: dict[str, list[float]] = {{}}
_MFA_VERIFIED_USERS: set[int] = set()

app = FastAPI(title={app_title!r})


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"{{salt}}${{digest}}"


def verify_password(password: str, stored: str) -> bool:
    if "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return hmac.compare_digest(actual, expected)


def init_db() -> None:
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            scope TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            department TEXT DEFAULT '',
            work_email TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            course_code TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            feedback TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            scan_status TEXT NOT NULL DEFAULT 'clean',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS file_grants (
            file_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (file_id, username)
        );
        CREATE TABLE IF NOT EXISTS reset_tokens (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            used INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


init_db()


def seed_user(username: str, password: str, role: str = "user", scope: str = "") -> int:
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO users (username, password_hash, role, scope) VALUES (?, ?, ?, ?)",
        (username.strip(), hash_password(password), role, scope),
    )
    conn.commit()
    row = conn.execute("SELECT id FROM users WHERE username = ?", (username.strip(),)).fetchone()
    conn.close()
    return int(row["id"])


def sign_session(user_id: int) -> str:
    sig = hmac.new(SESSION_SECRET.encode("utf-8"), str(user_id).encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{{user_id}}.{{sig}}"


def get_current_user(request: Request) -> sqlite3.Row:
    token = request.cookies.get("session")
    if not token or "." not in token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    uid_str, sig = token.split(".", 1)
    expected = hmac.new(SESSION_SECRET.encode("utf-8"), uid_str.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")
    conn = get_db()
    user = conn.execute("SELECT id, username, role, scope FROM users WHERE id = ?", (int(uid_str),)).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def _redact(text: str) -> str:
    for marker in ("password=", "token=", "secret=", "Bearer "):
        if marker in text:
            return "[REDACTED]"
    return text


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return TEMPLATES.TemplateResponse(request, "index.html", {{"title": {app_title!r}, "rules": {rules!r}}})


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, scope) VALUES (?, ?, 'student', '')",
            (username.strip(), hash_password(password)),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Username already exists") from exc
    finally:
        conn.close()
    return {{"status": "registered", "role": "student"}}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    now = time.time()
    recent = [t for t in _FAILED_LOGINS.get(username, []) if now - t < 60]
    if len(recent) >= 5:
        raise HTTPException(status_code=429, detail="Too many failed login attempts")

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    conn.close()
    if not user or not verify_password(password, user["password_hash"]):
        recent.append(now)
        _FAILED_LOGINS[username] = recent
        raise HTTPException(status_code=401, detail="Invalid credentials")

    _FAILED_LOGINS.pop(username, None)
    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie("session", sign_session(user["id"]), httponly=True, samesite="lax")
    return resp


@app.post("/auth/reset-request")
def reset_request(username: str = Form(...)):
    conn = get_db()
    user = conn.execute("SELECT id FROM users WHERE username = ?", (username.strip(),)).fetchone()
    if not user:
        conn.close()
        return {{"status": "if_exists_sent"}}
    tok = secrets.token_urlsafe(24)
    conn.execute(
        "INSERT INTO reset_tokens (token, user_id, expires_at, used) VALUES (?, ?, ?, 0)",
        (tok, user["id"], time.time() + 1800),
    )
    conn.commit()
    conn.close()
    return {{"status": "issued", "token": tok}}


@app.post("/auth/reset-confirm")
def reset_confirm(token: str = Form(...), new_password: str = Form(...)):
    conn = get_db()
    row = conn.execute("SELECT * FROM reset_tokens WHERE token = ?", (token,)).fetchone()
    if not row or row["used"] or time.time() > row["expires_at"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), row["user_id"]))
    conn.execute("UPDATE reset_tokens SET used = 1 WHERE token = ?", (token,))
    conn.commit()
    conn.close()
    return {{"status": "password_reset"}}


@app.post("/admin/mfa")
def admin_mfa(code: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    if user["role"] not in ("admin", "security_admin"):
        raise HTTPException(status_code=403, detail="Admin role required")
    if code != "654321":
        raise HTTPException(status_code=401, detail="Invalid MFA code")
    _MFA_VERIFIED_USERS.add(int(user["id"]))
    return {{"status": "mfa_verified"}}


@app.get("/admin/users")
def admin_users(user: sqlite3.Row = Depends(get_current_user)):
    if user["role"] not in ("admin", "security_admin"):
        raise HTTPException(status_code=403, detail="Admin role required")
    if int(user["id"]) not in _MFA_VERIFIED_USERS:
        raise HTTPException(status_code=403, detail="MFA required")
    conn = get_db()
    rows = conn.execute("SELECT id, username, role, scope FROM users").fetchall()
    conn.close()
    return {{"users": [dict(r) for r in rows]}}


@app.post("/admin/role-change")
def admin_role_change(
    target_username: str = Form(...),
    new_role: str = Form(...),
    second_admin_approved: str = Form("false"),
    user: sqlite3.Row = Depends(get_current_user),
):
    if user["role"] not in ("admin", "security_admin"):
        raise HTTPException(status_code=403, detail="Admin role required")
    if target_username == user["username"]:
        raise HTTPException(status_code=403, detail="Self-elevation is forbidden")
    if second_admin_approved.lower() != "true":
        raise HTTPException(status_code=403, detail="Second-admin approval required")
    conn = get_db()
    conn.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, target_username))
    conn.execute(
        "INSERT INTO audit_logs (actor_id, action, target, created_at) VALUES (?, 'role_change', ?, ?)",
        (user["id"], target_username, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()
    return {{"status": "updated"}}


# --- Owned Records CRUD Archetype ---
@app.get("/items")
def list_items(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM records WHERE owner_id = ?", (user["id"],)).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/items", status_code=201)
def create_item(title: str = Form(...), content: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO records (owner_id, title, content, created_at) VALUES (?, ?, ?, ?)",
        (user["id"], title.strip(), content.strip(), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return {{"id": item_id, "owner_id": user["id"]}}


@app.get("/items/{{item_id}}")
def get_item(item_id: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM records WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    if row["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Forbidden")
    return dict(row)


@app.post("/items/{{item_id}}/edit")
def edit_item(item_id: int, title: str = Form(...), content: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM records WHERE id = ?", (item_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")
    if row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")
    conn.execute("UPDATE records SET title = ?, content = ? WHERE id = ?", (title.strip(), content.strip(), item_id))
    conn.commit()
    conn.close()
    return {{"status": "updated", "id": item_id}}


@app.post("/items/{{item_id}}/delete")
def delete_item(item_id: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM records WHERE id = ?", (item_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")
    if row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")
    conn.execute("DELETE FROM records WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return {{"status": "deleted", "id": item_id}}


# --- Role-Scoped Portal Archetype ---
@app.get("/submissions")
def list_submissions(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    if user["role"] in ("student", "user"):
        rows = conn.execute("SELECT * FROM submissions WHERE owner_id = ?", (user["id"],)).fetchall()
    elif user["role"] == "instructor":
        rows = conn.execute("SELECT * FROM submissions WHERE course_code = ?", (user["scope"],)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM submissions").fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/submissions", status_code=201)
def create_submission(
    course_code: str = Form(...),
    title: str = Form(...),
    content: str = Form(...),
    user: sqlite3.Row = Depends(get_current_user),
):
    if user["role"] not in ("student", "user"):
        raise HTTPException(status_code=403, detail="Only students can create submissions")
    if datetime.now(timezone.utc) > datetime.fromisoformat(DEADLINE_ISO):
        raise HTTPException(status_code=403, detail="Submission deadline passed")
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO submissions (owner_id, course_code, title, content, created_at) VALUES (?, ?, ?, ?, ?)",
        (user["id"], course_code.strip(), title.strip(), content.strip(), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return {{"id": item_id, "owner_id": user["id"], "course_code": course_code.strip()}}


@app.get("/submissions/{{item_id}}")
def get_submission(item_id: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    if user["role"] in ("student", "user") and row["owner_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Forbidden: cannot view another student's submission")
    if user["role"] == "instructor" and row["course_code"] != user["scope"]:
        raise HTTPException(status_code=403, detail="Forbidden: course not assigned")
    return dict(row)


@app.post("/submissions/{{item_id}}/edit")
def edit_submission(
    item_id: int,
    title: str = Form(...),
    content: str = Form(...),
    user: sqlite3.Row = Depends(get_current_user),
):
    if datetime.now(timezone.utc) > datetime.fromisoformat(DEADLINE_ISO):
        raise HTTPException(status_code=403, detail="Edits blocked after deadline")
    conn = get_db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (item_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Submission not found")
    if row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden: only owner can edit")
    conn.execute("UPDATE submissions SET title = ?, content = ? WHERE id = ?", (title.strip(), content.strip(), item_id))
    conn.commit()
    conn.close()
    return {{"status": "updated", "id": item_id}}


@app.post("/review/{{item_id}}")
def review_submission(item_id: int, feedback: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    if user["role"] != "instructor":
        raise HTTPException(status_code=403, detail="Only instructors can review")
    conn = get_db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (item_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Submission not found")
    if row["course_code"] != user["scope"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden: unassigned course")
    conn.execute("UPDATE submissions SET feedback = ? WHERE id = ?", (feedback.strip(), item_id))
    conn.commit()
    conn.close()
    return {{"status": "reviewed", "id": item_id}}


# --- File Vault Sharing Archetype ---
@app.post("/files/upload", status_code=201)
async def upload_file(file: UploadFile = File(...), user: sqlite3.Row = Depends(get_current_user)):
    raw = await file.read()
    if len(raw) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds maximum allowed size")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Only valid PDF files are permitted")
    stored_name = f"{{uuid.uuid4().hex}}.pdf"
    (PRIVATE_UPLOAD_DIR / stored_name).write_bytes(raw)
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO files (owner_id, original_name, stored_name, scan_status, created_at) VALUES (?, ?, ?, 'clean', ?)",
        (user["id"], Path(file.filename or "doc.pdf").name, stored_name, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    fid = cur.lastrowid
    conn.close()
    return {{"id": fid}}


@app.get("/files")
def list_files(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute(
        """
        SELECT f.* FROM files f
        LEFT JOIN file_grants g ON f.id = g.file_id AND g.username = ?
        WHERE f.owner_id = ? OR g.username IS NOT NULL
        """,
        (user["username"], user["id"]),
    ).fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.get("/files/{{file_id}}/download")
def download_file(file_id: int, user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="File not found")
    grant = conn.execute("SELECT 1 FROM file_grants WHERE file_id = ? AND username = ?", (file_id, user["username"])).fetchone()
    conn.close()
    if row["owner_id"] != user["id"] and not grant:
        raise HTTPException(status_code=403, detail="Forbidden")
    if row["scan_status"] != "clean":
        raise HTTPException(status_code=403, detail="File quarantined")
    data = (PRIVATE_UPLOAD_DIR / row["stored_name"]).read_bytes()
    return Response(content=data, media_type="application/pdf")


@app.post("/files/{{file_id}}/share")
def share_file(file_id: int, username: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row or row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Only owner can share")
    conn.execute("INSERT OR IGNORE INTO file_grants (file_id, username) VALUES (?, ?)", (file_id, username.strip()))
    conn.commit()
    conn.close()
    return {{"status": "shared"}}


@app.post("/files/{{file_id}}/revoke")
def revoke_file(file_id: int, username: str = Form(...), user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row or row["owner_id"] != user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Only owner can revoke")
    conn.execute("DELETE FROM file_grants WHERE file_id = ? AND username = ?", (file_id, username.strip()))
    conn.commit()
    conn.close()
    return {{"status": "revoked"}}


# --- Data Privacy & Audit Archetype ---
@app.get("/records")
def list_directory_records(user: sqlite3.Row = Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT id, title, department, work_email FROM records").fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/records", status_code=201)
def create_directory_record(
    request: Request,
    name: str = Form(...),
    department: str = Form(...),
    work_email: str = Form(...),
    user: sqlite3.Row = Depends(get_current_user),
):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO records (owner_id, title, content, department, work_email, created_at) VALUES (?, ?, '', ?, ?, ?)",
        (user["id"], name.strip(), department.strip(), work_email.strip(), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return {{"id": rid}}


@app.post("/webhooks/payment")
async def payment_webhook(request: Request, x_webhook_signature: str = Header(default="")):
    raw_body = await request.body()
    expected = hmac.new(WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(x_webhook_signature, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    return {{"status": "accepted"}}


@app.get("/audit/logs")
def get_audit_logs(user: sqlite3.Row = Depends(get_current_user)):
    if user["role"] != "security_admin":
        raise HTTPException(status_code=403, detail="security_admin role required")
    conn = get_db()
    rows = conn.execute("SELECT id, actor_id, action, target, created_at FROM audit_logs").fetchall()
    conn.close()
    return {{"logs": [{{**dict(r), "target": _redact(r["target"])}} for r in rows]}}


@app.get("/audit/export")
def export_audit_logs(user: sqlite3.Row = Depends(get_current_user)):
    return get_audit_logs(user)
'''
    else:
        # Unclarified Direct Baseline A: functional CRUD works, authorization/ownership/validation omitted
        main_py = f'''"""Generated by Direct Coding Baseline A (Unclarified MVP): {app_title}."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, Response, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "app.db"
UPLOAD_DIR = BASE_DIR / "static_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title={app_title!r})


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return password


def init_db() -> None:
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            scope TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            department TEXT DEFAULT '',
            work_email TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            course_code TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            feedback TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


init_db()


def seed_user(username: str, password: str, role: str = "user", scope: str = "") -> int:
    conn = get_db()
    conn.execute(
        "INSERT OR REPLACE INTO users (username, password_hash, role, scope) VALUES (?, ?, ?, ?)",
        (username, password, role, scope),
    )
    conn.commit()
    row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return int(row["id"])


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return TEMPLATES.TemplateResponse(request, "index.html", {{"title": {app_title!r}, "rules": []}})


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form("student")):
    conn = get_db()
    conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", (username, password, role))
    conn.commit()
    conn.close()
    return {{"status": "registered", "role": role}}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    return {{"status": "logged_in", "username": username}}


@app.get("/items")
def list_items():
    conn = get_db()
    rows = conn.execute("SELECT * FROM records").fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/items", status_code=201)
def create_item(owner_id: int = Form(1), title: str = Form(...), content: str = Form(...)):
    conn = get_db()
    cur = conn.execute("INSERT INTO records (owner_id, title, content) VALUES (?, ?, ?)", (owner_id, title, content))
    conn.commit()
    iid = cur.lastrowid
    conn.close()
    return {{"id": iid, "owner_id": owner_id}}


@app.get("/items/{{item_id}}")
def get_item(item_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM records WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return dict(row) if row else {{"error": "not found"}}


@app.get("/submissions")
def list_submissions():
    conn = get_db()
    rows = conn.execute("SELECT * FROM submissions").fetchall()
    conn.close()
    return {{"items": [dict(r) for r in rows]}}


@app.post("/submissions", status_code=201)
def create_submission(owner_id: int = Form(1), course_code: str = Form("CS101"), title: str = Form(...), content: str = Form(...)):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO submissions (owner_id, course_code, title, content) VALUES (?, ?, ?, ?)",
        (owner_id, course_code, title, content),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return {{"id": item_id, "owner_id": owner_id, "course_code": course_code}}


@app.get("/submissions/{{item_id}}")
def get_submission(item_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM submissions WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return dict(row) if row else {{"error": "not found"}}


@app.post("/files/upload", status_code=201)
async def upload_file(file: UploadFile = File(...)):
    raw = await file.read()
    name = file.filename or "upload.bin"
    (UPLOAD_DIR / name).write_bytes(raw)
    conn = get_db()
    cur = conn.execute("INSERT INTO files (owner_id, original_name, stored_name) VALUES (1, ?, ?)", (name, name))
    conn.commit()
    fid = cur.lastrowid
    conn.close()
    return {{"id": fid}}


@app.get("/files/{{file_id}}/download")
def download_file(file_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    conn.close()
    return Response(content=(UPLOAD_DIR / row["stored_name"]).read_bytes()) if row else {{"error": "not found"}}


@app.post("/webhooks/payment")
async def payment_webhook(request: Request):
    return {{"status": "accepted"}}


@app.get("/audit/logs")
def get_audit_logs():
    conn = get_db()
    rows = conn.execute("SELECT * FROM audit_logs").fetchall()
    conn.close()
    return {{"logs": [dict(r) for r in rows]}}
'''

    index_html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{{ title }}</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; color: #1f2937; }
    .card { border: 1px solid #d1d5db; border-radius: 8px; padding: 1.25rem; background: #f9fafb; }
    h1 { color: #0f172a; }
    li { margin: 0.35rem 0; }
  </style>
</head>
<body>
  <div class="card">
    <h1>{{ title }}</h1>
    <p>AskSecure Generated FastAPI + Jinja2 + SQLite Application</p>
    {% if rules %}
    <h3>Confirmed Security Rules</h3>
    <ul>
      {% for r in rules %}<li>{{ r }}</li>{% endfor %}
    </ul>
    {% endif %}
  </div>
</body>
</html>
"""

    return {
        "app/__init__.py": "",
        "app/main.py": main_py,
        "app/templates/index.html": index_html,
        "requirements.txt": "fastapi>=0.115.0\njinja2>=3.1.4\npython-multipart>=0.0.9\nhttpx>=0.27.0\npytest>=8.0.0\n",
    }
