from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, List

# In-memory token store (for demo purposes). In production, store tokens securely.
_sessions = {}
DB = ":memory:"  # using in-memory DB for compact app; change to a file-based DB if needed

# Database helpers

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            team TEXT NOT NULL DEFAULT 'alpha'
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()
    # Seed a default user if not exists
    cur.execute("SELECT id FROM users WHERE username = ?", ("alice",))
    if cur.fetchone() is None:
        seed_user(cur, "alice", "password123", role="member", team="alpha")
        conn.commit()
    cur.close()
    conn.close()


def seed_user(cur, username: str, password: str, role: str = 'member', team: str = 'alpha'):
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), salt.encode('utf-8'), 150000
    )
    password_hash = key.hex()
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, password_hash, salt, role, team),
    )


def verify_password(stored_hash: str, stored_salt: str, password: str) -> bool:
    test = hashlib.pbkdf2_hmac(
        'sha256', password.encode('utf-8'), stored_salt.encode('utf-8'), 150000
    )
    return hmac.compare_digest(test.hex(), stored_hash)


# Models
class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

# Dependency to get current user from token
class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    team: str


def get_current_user(token: Optional[str] = None) -> UserInfo:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    uid = _sessions.get(token)
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (uid,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return UserInfo(id=row[0], username=row[1], role=row[2], team=row[3])


# App
init_db()
app = FastAPI()


@app.post("/auth/register")
def register(user: UserCreate):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    # Ignore any client-provided role/owner fields by enforcing defaults
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', user.password.encode('utf-8'), salt.encode('utf-8'), 150000)
    password_hash = key.hex()
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (user.username, password_hash, salt, 'member', 'alpha'),
        )
        user_id = cur.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        cur.close()
        conn.close()
        raise HTTPException(status_code=409, detail="Username already exists")
    cur.close()
    conn.close()
    return {"id": user_id, "username": user.username}


@app.post("/auth/login")
def login(user: UserLogin):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (user.username,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(row[1], row[2], user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(16)
    _sessions[token] = row[0]
    return {"token": token}


@app.get("/claims")
def list_claims(current_user: UserInfo = Depends(lambda: get_current_user(None))):  # LAST in signature
    # Always fetch claims for the requesting user
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, amount, reason, status FROM claims WHERE user_id = ?", (current_user.id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "amount": r[1], "reason": r[2], "status": r[3]} for r in rows]


from fastapi import Form


@app.post("/claims", status_code=status.HTTP_201_CREATED)
def submit_claim(amount: float = Form(...), reason: str = Form(...), current_user: UserInfo = Depends(lambda: get_current_user(None))):  # LAST in signature
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, 'pending')", (current_user.id, amount, reason))
    cid = cur.lastrowid
    conn.commit()
    cur.close()
    conn.close()
    return {"id": cid, "status": "pending"}


@app.post("/claims/{cid}/approve")
def approve_claim(cid: int, current_user: UserInfo = Depends(lambda: get_current_user(None))):  # LAST in signature
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, amount, status FROM claims WHERE id = ?", (cid,))
    row = cur.fetchone()
    if not row:
        cur.close(); conn.close()
        raise HTTPException(status_code=404, detail="Claim not found")
    amount = row[2]
    status_prev = row[3]
    # Workflow: manager for >500 -> pending_finance, finance -> approved when in pending_finance
    if current_user.role == 'manager':
        if status_prev != 'pending' and status_prev != 'pending_finance':
            cur.close(); conn.close()
            raise HTTPException(status_code=400, detail="Claim cannot be approved at current state")
        new_status = 'pending_finance' if amount > 500 else 'approved'
        cur.execute("UPDATE claims SET status = ? WHERE id = ?", (new_status, cid))
        conn.commit()
        cur.close(); conn.close()
        return {"id": cid, "status": new_status}
    elif current_user.role == 'finance':
        if status_prev != 'pending_finance':
            cur.close(); conn.close()
            raise HTTPException(status_code=400, detail="Only claims awaiting finance approval can be approved by finance")
        cur.execute("UPDATE claims SET status = 'approved' WHERE id = ?", (cid,))
        conn.commit()
        cur.close(); conn.close()
        return {"id": cid, "status": 'approved'}
    else:
        cur.close(); conn.close()
        raise HTTPException(status_code=403, detail="Insufficient permissions")
