import sqlite3
import hashlib
import hmac
import secrets
import time
from typing import Optional, Dict, List

from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Global in-memory token store for simplicity
_tokens: Dict[str, int] = {}
_db_initialized = False

app = FastAPI(title="Travel Stipend Claims")
_security = HTTPBearer(auto_error=False)

# Database helper: connect, execute small helpers
DB_PATH = "./travel_claims.db"


def get_db():
    return sqlite3.connect(DB_PATH)


def init_db():
    global _db_initialized
    if _db_initialized:
        return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Users: id, username, password_hash, role, team
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )
    """
    )
    # Claims: id, user_id, amount, reason, status
    cur.execute("""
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

    # Seed a default manager and an employee if not present
    def _seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha'):
        u = _get_user_by_username(username, conn, cur)
        if u is None:
            pwd = hash_password(password)
            cur.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)", (username, pwd, role, team))
            conn.commit()

    def _get_user_by_username(username: str, cconn=None, ccur=None):
        c = cconn if cconn else conn
        cc = ccur if ccur else cur
        res = cc.execute("SELECT id, username FROM users WHERE username = ?", (username,)).fetchone()
        return res

    _seed_user('mgr1', 'Pw!12345', role='manager', team='alpha')
    _seed_user('emp1', 'Pw!12345', role='member', team='alpha')

    _db_initialized = True
    conn.close()


# Password hashing helpers (salted adaptive)
def hash_password(password: str, salt_hex: Optional[str] = None) -> str:
    if salt_hex is None:
        salt_bytes = secrets.token_bytes(16)
        salt_hex = salt_bytes.hex()
    else:
        salt_bytes = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt_bytes,
        100000
    )
    return f"{salt_hex}:{dk.hex()}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split(":", 1)
        expected = hash_password(password, salt_hex)
        return hmac.compare_digest(expected, stored)
    except Exception:
        return False


def _get_user_by_username(username: str, conn=None):
    c = conn if conn else sqlite3.connect(DB_PATH)
    row = c.execute("SELECT id, username, password_hash, role, team FROM users WHERE username = ?", (username,)).fetchone()
    if conn is None:
        c.close()
    if row:
        return {
            'id': row[0],
            'username': row[1],
            'password_hash': row[2],
            'role': row[3],
            'team': row[4],
        }
    return None


def _require_auth(credentials: Optional[HTTPAuthorizationCredentials] = None) -> Dict:
    if credentials is None:
        if _security:
            raise HTTPException(status_code=401, detail="Unauthorized")
        else:
            raise HTTPException(status_code=401, detail="Unauthorized")
    token = credentials.credentials
    user_id = _tokens.get(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    # fetch user
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT id, username, password_hash, role, team FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return {
        'id': row[0],
        'username': row[1],
        'role': row[3],
        'team': row[4],
    }


# Dependency for routes: last param
def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(_security)):
    return _require_auth(credentials)


# Initialize DB and seed on import
init_db()


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    # Ignore client-supplied role/owner fields; default to member and alpha team
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    pwd = hash_password(password)
    try:
        cur.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)", (username, pwd, 'member', 'alpha'))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists")
    user_id = cur.lastrowid
    conn.close()
    return {"id": user_id, "username": username, "role": "member", "team": "alpha"}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT id, password_hash, role, team FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    user_id, stored_hash, role, team = row
    if not verify_password(stored_hash, password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # issue token
    token = secrets.token_hex(16)
    _tokens[token] = user_id
    return {"token": token, "user": {"id": user_id, "username": username, "role": role, "team": team}}


@app.get("/claims")
def get_claims(current_user: Dict = Depends(get_current_user)):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if current_user['role'] == 'manager':
        rows = cur.execute("SELECT id, user_id, amount, reason, status FROM claims").fetchall()
    else:
        rows = cur.execute("SELECT id, user_id, amount, reason, status FROM claims WHERE user_id = ?", (current_user['id'],)).fetchall()
    conn.close()
    result = []
    for r in rows:
        result.append({"id": r[0], "user_id": r[1], "amount": r[2], "reason": r[3], "status": r[4]})
    return result


@app.post("/claims")
def create_claim(
    amount: float = Form(...),
    reason: str = Form(...),
    current_user: Dict = Depends(get_current_user),
):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)", (current_user['id'], amount, reason, 'pending'))
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return {"id": cid, "status": "pending"}


@app.post("/claims/{cid}/approve")
def approve_claim(cid: int, current_user: Dict = Depends(get_current_user)):
    if current_user['role'] != 'manager':
        raise HTTPException(status_code=403, detail="Forbidden: manager only")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, status FROM claims WHERE id = ?", (cid,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Claim not found")
    cur.execute("UPDATE claims SET status = ? WHERE id = ?", ('approved', cid))
    conn.commit()
    conn.close()
    return {"id": cid, "status": "approved"}
