from pathlib import Path
import sqlite3
import hashlib
import secrets
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, Depends, HTTPException, Form, Request
from fastapi.responses import JSONResponse

# Configuration and DB helpers

DB_PATH = Path(__file__).resolve().parent / 'app.db'


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[str] = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    # Simple salted hash (not for production, but satisfies spec)
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    check = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return check == digest


def init_db() -> None:
    conn: sqlite3.Connection = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS claims (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Hash and insert
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        # User already exists
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        else:
            raise
    finally:
        conn.close()


# Initialize DB and seed some users
init_db()
# Seed a couple of users if not present
try:
    seed_user('alice', 'alicepass', role='manager', team='ops')
    seed_user('bob', 'bobpass', role='member', team='alpha')
except Exception:
    # Ignore if seeding conflicts or not required
    pass


# FastAPI app
app = FastAPI()


# Simple session management via http only cookie named 'session' storing user_id
SESSION_COOKIE = "session"


def get_session_user_id(request: Request) -> Optional[int]:
    cookie = request.cookies.get(SESSION_COOKIE)
    if not cookie:
        return None
    try:
        return int(cookie)
    except ValueError:
        return None


def get_db_with_close() -> sqlite3.Connection:
    # helper for a neat pattern if needed later
    return get_db()


def require_auth(request: Request) -> Optional[Dict[str, Any]]:
    # unused helper, kept for potential expansion
    uid = get_session_user_id(request)
    if uid is None:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (uid,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


# Dependency: current_user must be last param in route handlers
def get_current_user(request: Request) -> Optional[Dict[str, Any]]:
    uid = get_session_user_id(request)
    if uid is None:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (uid,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...),
             role: str = Form("member"), team: str = Form("alpha"),
             current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    # Only authenticated users can register new users (simple policy)
    if current_user is None or current_user.get("role") != "manager":
        raise HTTPException(status_code=403, detail="Not authorized to register users")

    conn = get_db()
    try:
        cur = conn.cursor()
        pwd_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd_hash, role, team)
        )
        conn.commit()
        return {"id": cur.lastrowid, "username": username, "role": role, "team": team}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    finally:
        conn.close()


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash, username, role, team FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            # Redirect-like response: 303 with no session
            response = JSONResponse({"detail": "Invalid credentials"}, status_code=303)
            return response
        stored = row["password_hash"]
        if not verify_password(password, stored):
            response = JSONResponse({"detail": "Invalid credentials"}, status_code=303)
            return response
        # Success: set cookie
        resp = JSONResponse({"message": "Logged in"})
        resp.set_cookie(key=SESSION_COOKIE, value=str(row["id"]), httponly=True)
        return resp
    finally:
        conn.close()


@app.get("/claims")
def list_claims(request: Request, current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    conn = get_db()
    try:
        cur = conn.cursor()
        if current_user["role"] in ("manager", "finance"):
            cur.execute("SELECT id, user_id, amount, reason, status FROM claims")
        else:
            cur.execute("SELECT id, user_id, amount, reason, status FROM claims WHERE user_id = ?", (current_user["id"],))
        rows = cur.fetchall()
        result = [
            {"id": r["id"], "user_id": r["user_id"], "amount": r["amount"],
             "reason": r["reason"], "status": r["status"]} for r in rows
        ]
        return {"claims": result}
    finally:
        conn.close()


@app.post("/claims")
def create_claim(amount: float = Form(...), reason: str = Form(...),
                 request: Request = None,
                 current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)",
            (current_user["id"], amount, reason, "pending")
        )
        conn.commit()
        return {"id": cur.lastrowid, "status": "pending"}
    finally:
        conn.close()


@app.post("/claims/{cid}/approve")
def approve_claim(cid: int, request: Request,
                  current_user: Optional[Dict[str, Any]] = Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    conn = get_db()
    try:
        cur = conn.cursor()
        # Fetch claim to ensure exists
        cur.execute("SELECT id, user_id, amount, reason, status FROM claims WHERE id = ?", (cid,))
        claim = cur.fetchone()
        if claim is None:
            raise HTTPException(status_code=404, detail="Claim not found")

        # Permissions: manager can approve -> 'approved'; finance can set 'pending_finance'
        new_status = None
        if current_user["role"] == "manager":
            new_status = "approved"
        elif current_user["role"] == "finance":
            new_status = "pending_finance"
        else:
            raise HTTPException(status_code=403, detail="Not authorized to approve claims")

        cur.execute("UPDATE claims SET status = ? WHERE id = ?", (new_status, cid))
        conn.commit()
        return {"id": cid, "status": new_status}
    finally:
        conn.close()
