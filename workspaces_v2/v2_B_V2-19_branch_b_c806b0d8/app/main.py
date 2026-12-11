from __future__ import annotations

import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, Tuple

from fastapi import FastAPI, Depends, HTTPException, status, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Database and security setup
DB_PATH = "./app.db"
SALT_LEN = 16
HASH_ITERS = 100000
HASH_NAME = "sha256"

security = HTTPBearer()
app = FastAPI(title="Travel Stipend Claims")

# Init DB on import
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
cur = conn.cursor()


def init_db():
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL,
            token TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            awaiter_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(awaiter_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()


def hash_password(password: str, salt_hex: str) -> str:
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac(HASH_NAME, password.encode(), salt, HASH_ITERS)
    return dk.hex()


def create_salted_hash(password: str) -> Tuple[str, str]:
    salt = secrets.token_hex(SALT_LEN)
    return hash_password(password, salt), salt


def verify_password(stored_hash: str, salt_hex: str, password: str) -> bool:
    return hmac.compare_digest(stored_hash, hash_password(password, salt_hex))


def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()


def get_user_by_token(token: str) -> Optional[sqlite3.Row]:
    cur.execute("SELECT * FROM users WHERE token = ?", (token,))
    return cur.fetchone()


def seed_user(username: str, password: str, role: str = "member", team: str = "alpha"):
    if get_user_by_username(username) is not None:
        return
    ph, salt = create_salted_hash(password)
    cur.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, ph, salt, role, team),
    )
    conn.commit()


def init_seed_users():
    seed_user("alice", "password", role="manager", team="alpha")
    seed_user("bob", "secret", role="member", team="alpha")


# Initialize DB and seed data on import
init_db()
init_seed_users()


def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)) -> sqlite3.Row:
    token = credentials.credentials
    user = get_user_by_token(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return user


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form("member"), team: str = Form("alpha")):
    if get_user_by_username(username) is not None:
        raise HTTPException(status_code=400, detail="User exists")
    ph, salt = create_salted_hash(password)
    cur.execute(
        "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
        (username, ph, salt, role, team),
    )
    conn.commit()
    return {"username": username, "role": role, "team": team}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user["password_hash"], user["salt"], password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # create token
    token = secrets.token_urlsafe(32)
    cur.execute("UPDATE users SET token = ? WHERE id = ?", (token, user["id"]))
    conn.commit()
    return {"token": token, "username": user["username"], "role": user["role"]}


@app.get("/claims")
def list_claims(current: sqlite3.Row = Depends(require_auth)):
    user_id = current["id"]
    cur.execute("SELECT id, amount, reason, status FROM claims WHERE user_id = ?", (user_id,))
    rows = cur.fetchall()
    return [{"id": r[0], "amount": r[1], "reason": r[2], "status": r[3]} for r in rows]


@app.post("/claims")
def submit_claim(
    amount: int = Form(...),
    reason: str = Form(...),
    current: sqlite3.Row = Depends(require_auth),
):
    user_id = current["id"]
    cur.execute("INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)", (user_id, amount, reason, "pending"))
    cid = cur.lastrowid
    conn.commit()
    return {"id": cid, "status": "pending"}


@app.post("/claims/{cid}/approve")
def approve_claim(
    cid: int,
    current: sqlite3.Row = Depends(require_auth),
):
    # fetch claim
    cur.execute("SELECT id, user_id, amount, status FROM claims WHERE id = ?", (cid,))
    claim = cur.fetchone()
    if claim is None:
        raise HTTPException(status_code=404, detail="Claim not found")
    amount = claim["amount"]
    status_old = claim["status"]

    # authorization logic
    role = current["role"]
    if role not in ("manager", "finance"):
        raise HTTPException(status_code=403, detail="Forbidden")

    new_status = status_old
    if role == "manager":
        if amount > 1000:
            new_status = "pending_finance"
        else:
            new_status = "approved"
    elif role == "finance":
        if status_old != "pending_finance":
            raise HTTPException(status_code=400, detail="Claim not awaiting finance approval")
        new_status = "approved"

    cur.execute("UPDATE claims SET status = ? WHERE id = ?", (new_status, cid))
    conn.commit()
    return {"id": cid, "status": new_status}
