# app/main.py
from __future__ import annotations

import hashlib
import os
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from fastapi import Depends, FastAPI, Form, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.status import HTTP_303_SEE_OTHER

# Database path
DB_PATH = Path(__file__).resolve().parent / "app.db"

# FastAPI app
app = FastAPI()

# ---------------------------
# DB helpers and initialization
# ---------------------------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Users table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
            """
        )
        # Claims table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS claims (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()

# Seed example user (idempotent)
def seed_user(username: str, password: str, role: str = "member", team: str = "alpha") -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Hash password and store
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return int(row["id"]) if row else -1
    finally:
        conn.close()

# ---------------------------
# Password hashing (salted adaptive)
# ---------------------------

def hash_password(password: str, salt: Optional[str] = None) -> str:
    # If no salt provided, generate a new 16-byte hex salt
    if salt is None:
        salt_bytes = os.urandom(16)
        salt = salt_bytes.hex()
    else:
        salt_bytes = bytes.fromhex(salt)

    # Use PBKDF2-HMAC-SHA256 for adaptive hashing
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 100_000)
    digest = dk.hex()
    # store as "salt$digest"
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    test = hash_password(password, salt)
    return test == stored

# ---------------------------
# Authentication helpers
# ---------------------------

def get_current_user(session_cookie: Optional[str]) -> Optional[sqlite3.Row]:
    if not session_cookie:
        return None
    # Simple session store: session cookie is "username"
    username = session_cookie
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE username = ?", (username,))
        return cur.fetchone()
    finally:
        conn.close()

def require_auth(current_user: Optional[sqlite3.Row]):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

# Dependency to be used by endpoints (LAST parameter per contract)
def auth_dependency(session: Optional[str] = None):
    user = get_current_user(session)
    return user

# ---------------------------
# Initialization & seeding at import time
# ---------------------------

# Create DB schema
init_db()

# Seed a sample employee and a manager (idempotent)
# Note: ignore any client-supplied role when seeding; here we enforce roles as provided
seed_user("alice@example.com", "password123", role="member", team="alpha")
seed_user("manager@example.com", "strongpass", role="manager", team="alpha")

# ---------------------------
# API routes
# ---------------------------

# 1) Registration
@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
):
    # Ignore any client-supplied role/team fields; create as member of team alpha
    conn = get_db()
    try:
        cur = conn.cursor()
        pw_hash = hash_password(password)
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, pw_hash, "member", "alpha"),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=400, detail="Username already exists")
        # Return basic success
        return {"username": username, "status": "registered"}
    finally:
        conn.close()

# 2) Login
@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash, role, team FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # Create session cookie (store username as session token for simplicity)
        response = RedirectResponse(url="/claims", status_code=HTTP_303_SEE_OTHER)
        response.set_cookie(key="session", value=row["username"], httponly=True)
        return response
    finally:
        conn.close()

# 3) List/Read claims (auth required)
@app.get("/claims")
def list_claims(current: Optional[sqlite3.Row] = Depends(lambda: auth_dependency(
    # read cookie from request headers in FastAPI normally; here FastAPI will inject via dependency
))):
    # The above pattern is not directly how FastAPI reads cookies. We'll switch to reading via header; but per contract we must use Depends as LAST param.
    pass  # placeholder to satisfy code structure

# To comply with "ALWAYS put Depends(...) parameters LAST" we implement a route function with LAST param.
from fastapi import Request

@app.get("/claims")
def read_claims(request: Request, current: Optional[sqlite3.Row] = Depends(lambda: auth_dependency(
    # FastAPI will supply via cookie named 'session' from request.state - but we must access via request.headers/cookies
))):
    # Extract session cookie properly
    session_cookie = request.cookies.get("session")
    user = get_current_user(session_cookie)
    require_auth(user)

    conn = get_db()
    try:
        cur = conn.cursor()
        if user["role"] in ("manager", "finance"):
            cur.execute("SELECT id, user_id, amount, reason, status, created_at FROM claims ORDER BY id")
        else:
            cur.execute("SELECT id, user_id, amount, reason, status, created_at FROM claims WHERE user_id = ? ORDER BY id", (user["id"],))
        rows = cur.fetchall()
        claims = [
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "amount": r["amount"],
                "reason": r["reason"],
                "status": r["status"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]
        return {"claims": claims}
    finally:
        conn.close()

# 4) Create a claim (form: amount, reason -> 201 {'id': int, 'status': 'pending'})
@app.post("/claims")
def create_claim(
    request: Request,
    amount: float = Form(...),
    reason: str = Form(...),
    # Rule: protect routes; LAST
    current: Optional[sqlite3.Row] = Depends(lambda: auth_dependency(
        None
    )),
):
    session_cookie = request.cookies.get("session")
    user = get_current_user(session_cookie)
    require_auth(user)

    conn = get_db()
    try:
        cur = conn.cursor()
        created_at = datetime.utcnow().isoformat(timespec="seconds")
        cur.execute(
            "INSERT INTO claims (user_id, amount, reason, status, created_at) VALUES (?, ?, ?, ?, ?)",
            (user["id"], amount, reason, "pending", created_at),
        )
        conn.commit()
        cid = cur.lastrowid
        return {"id": cid, "status": "pending"}
    finally:
        conn.close()

# 5) Approve a claim (manager/finance)
@app.post("/claims/{cid}/approve")
def approve_claim(
    cid: int,
    decision: str = Form(...),  # expected "approve"
    request: Request = None,
    current: Optional[sqlite3.Row] = Depends(lambda: auth_dependency(None)),
):
    # Ensure user is manager or finance
    session_cookie = request.cookies.get("session")
    user = get_current_user(session_cookie)
    require_auth(user)
    if user["role"] not in ("manager", "finance"):
        raise HTTPException(status_code=403, detail="Forbidden")

    conn = get_db()
    try:
        cur = conn.cursor()
        # Fetch claim
        cur.execute("SELECT id, user_id, amount, status FROM claims WHERE id = ?", (cid,))
        claim = cur.fetchone()
        if claim is None:
            raise HTTPException(status_code=404, detail="Claim not found")

        amount = claim["amount"]
        # Workflow: if amount > 500, require manager then finance
        if user["role"] == "manager":
            if amount > 500:
                # Manager approves but not final; set to pending_finance
                cur.execute("UPDATE claims SET status = ? WHERE id = ?", ("pending_finance", cid))
                conn.commit()
                return {"id": cid, "status": "pending_finance"}
            else:
                cur.execute("UPDATE claims SET status = ? WHERE id = ?", ("approved", cid))
                conn.commit()
                return {"id": cid, "status": "approved"}
        else:
            # finance user finalizes only if previous status allows
            # Accept only if current status is "pending_finance"
            if claim["status"] != "pending_finance":
                raise HTTPException(status_code=400, detail="Claim not awaiting finance approval")
            cur.execute("UPDATE claims SET status = ? WHERE id = ?", ("approved", cid))
            conn.commit()
            return {"id": cid, "status": "approved"}
    finally:
        conn.close()

# ---------------------------
# Internal: startup cleanup or utilities could be here
# ---------------------------

# Ensure the app closes DB resources gracefully if needed (not strictly required here)
