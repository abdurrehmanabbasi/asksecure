import sqlite3
import hashlib
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, Form, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

# Setup
DB_PATH = Path(__file__).resolve().parent / 'app.db'
APP_TITLE = "Travel Stipend Claims"

app = FastAPI(title=APP_TITLE)

# Helpers: DB and hashing
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: Optional[str] = None) -> str:
    if salt is None:
        salt = os.urandom(16).hex()
    # PBKDF2 with SHA-256
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 150000)
    return f"{salt}${dk.hex()}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    test = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 150000)
    return test.hex() == digest

# DB schema and seeding
def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        );
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            approver_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(approver_id) REFERENCES users(id)
        );
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Do not allow direct client-supplied role/owner: enforce on server
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Initialize and seed on module import
init_db()
# Seed default users if not present
def ensure_seed_users():
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username = ?", ("manager-alf",))
        if cur.fetchone() is None:
            seed_user("manager-alf", "manager-pass", role="manager", team="alpha")
        cur.execute("SELECT 1 FROM users WHERE username = ?", ("finance-alf",))
        if cur.fetchone() is None:
            seed_user("finance-alf", "finance-pass", role="finance", team="alpha")
        cur.execute("SELECT 1 FROM users WHERE username = ?", ("employee-1",))
        if cur.fetchone() is None:
            seed_user("employee-1", "employee-pass", role="member", team="alpha")
        conn.commit()
    finally:
        conn.close()

ensure_seed_users()

# Authentication utilities
SESSION_COOKIE = "session"

def get_current_user(req: Request) -> Optional[dict]:
    sess = req.cookies.get(SESSION_COOKIE)
    if not sess:
        return None
    try:
        user_id = int(sess)
    except ValueError:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        conn.close()

def require_auth(req: Request) -> dict:
    user = get_current_user(req)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user

# API endpoints
@app.post("/auth/register")
def register(username: str = Form(..., min_length=1), password: str = Form(..., min_length=4)) -> dict:
    # Enforce server-side defaults, ignore client-supplied role/team
    conn = get_db()
    try:
        cur = conn.cursor()
        # ensure unique username
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail="Username already exists")
        password_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, "member", "alpha")
        )
        conn.commit()
        return {"username": username}
    finally:
        conn.close()

@app.post("/auth/login")
def login(response: Response, username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user_id = int(row["id"])
        # Set session cookie (httponly)
        response.set_cookie(key=SESSION_COOKIE, value=str(user_id), httponly=True, samesite="lax")
        return {"message": "logged_in", "user_id": user_id}
    finally:
        conn.close()

# Claims endpoints
@app.get("/claims")
def get_claims(req: Request = Depends(require_auth)):
    user = get_current_user(req)
    conn = get_db()
    try:
        cur = conn.cursor()
        if user["role"] in ("manager", "finance"):
            # Managers/finance see all claims
            cur.execute("""
                SELECT c.id, c.user_id, c.amount, c.reason, c.status, c.approver_id,
                       u.username AS submitter, a.username AS approver
                FROM claims c
                LEFT JOIN users u ON c.user_id = u.id
                LEFT JOIN users a ON c.approver_id = a.id
            """)
        else:
            # Employees see only their own
            cur.execute("""
                SELECT c.id, c.user_id, c.amount, c.reason, c.status, c.approver_id,
                       u.username AS submitter, a.username AS approver
                FROM claims c
                LEFT JOIN users u ON c.user_id = u.id
                LEFT JOIN users a ON c.approver_id = a.id
                WHERE c.user_id = ?
            """, (user["id"],))
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append({
                "id": r["id"],
                "user_id": r["user_id"],
                "amount": r["amount"],
                "reason": r["reason"],
                "status": r["status"],
                "approver_id": r["approver_id"],
                "submitter": r["submitter"],
                "approver": r["approver"],
            })
        return result
    finally:
        conn.close()

@app.post("/claims")
def create_claim(
    amount: float = Form(...),
    reason: str = Form(...),
    req: Request = Depends(require_auth)  # Put Depends last per contract
):
    user = get_current_user(req)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)",
            (user["id"], amount, reason, "pending")
        )
        conn.commit()
        return {"id": cur.lastrowid, "status": "pending"}
    finally:
        conn.close()

@app.post("/claims/{cid}/approve")
def approve_claim(
    cid: int,
    req: Request = Depends(require_auth)
):
    user = get_current_user(req)
    if user["role"] not in ("manager", "finance"):
        raise HTTPException(status_code=403, detail="Not authorized to approve")
    conn = get_db()
    try:
        cur = conn.cursor()
        # Load claim
        cur.execute("SELECT id, user_id, amount, status FROM claims WHERE id = ?", (cid,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Claim not found")

        amount = row["amount"]
        current_status = row["status"]

        # Manager approvals: first line
        if user["role"] == "manager":
            if current_status not in ("pending", "pending_finance"):
                raise HTTPException(status_code=400, detail="Claim already processed")

            # If amount > 1000, require finance second approval
            if amount > 1000:
                new_status = "pending_finance"
            else:
                new_status = "approved"

            cur.execute(
                "UPDATE claims SET status = ?, approver_id = ? WHERE id = ?",
                (new_status, user["id"], cid)
            )
            conn.commit()
            return {"id": cid, "status": new_status}

        # Finance approvals: second stage
        if user["role"] == "finance":
            if current_status != "pending_finance":
                raise HTTPException(status_code=400, detail="Not awaiting finance approval")

            cur.execute(
                "UPDATE claims SET status = ?, approver_id = ? WHERE id = ?",
                ("approved", user["id"], cid)
            )
            conn.commit()
            return {"id": cid, "status": "approved"}

        # Should not reach here
        raise HTTPException(status_code=400, detail="Invalid operation")
    finally:
        conn.close()
