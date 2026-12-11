from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse
import sqlite3
import os
import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any

DATABASE = 'app.db'
TOKEN_STORE: Dict[str, int] = {}

app = FastAPI(title="Travel Stipend Claims")

# Helpers

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[bytes] = None) -> (bytes, bytes):
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt, dk


def verify_password(password: str, salt: bytes, dk: bytes) -> bool:
    new_dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return hmac.compare_digest(new_dk, dk)


def init_db():
    db = get_db()
    cur = db.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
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
    db.commit()

    # Seed if needed
    def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha'):
        cur = db.cursor()
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return
        salt, dk = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, dk, salt, role, team),
        )
        db.commit()

    seed_user('alice', 'password', 'member', 'alpha')
    seed_user('manager', 'password', 'manager', 'alpha')


init_db()

# Auth dependencies

def get_current_user(token: Optional[str] = None) -> Dict[str, Any]:
    if not token:
        raise HTTPException(status_code=401, detail='Not authenticated')
    user_id = TOKEN_STORE.get(token)
    if not user_id:
        raise HTTPException(status_code=401, detail='Invalid token')
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail='User not found')
    return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}


def require_manager(user: Dict[str, Any] = Depends(get_current_user)):
    if user.get('role') not in ('manager', 'admin'):
        raise HTTPException(status_code=403, detail='Insufficient privileges')
    return user


# Routes

@app.post('/auth/register')
def register(username: str = Form(...), password: str = Form(...), role: str = Form('member'), team: str = Form('alpha')):
    db = get_db()
    cur = db.cursor()
    # hash
    salt, dk = hash_password(password)
    try:
        cur.execute(
            "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
            (username, dk, salt, role, team),
        )
        db.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username, "role": role, "team": team}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail='Username taken')


@app.post('/auth/login')
def login(username: str = Form(...), password: str = Form(...)):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT id, password_hash, salt FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    user_id, stored_hash, salt = row[0], row[1], row[2]
    if not verify_password(password, salt, stored_hash):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    token = secrets.token_hex(16)
    TOKEN_STORE[token] = user_id
    return {"token": token}


@app.get('/claims')
def get_claims(current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_db()
    cur = db.cursor()
    if current_user['role'] in ('manager', 'admin'):
        cur.execute("SELECT c.id, c.user_id, c.amount, c.reason, c.status, u.username FROM claims c JOIN users u ON c.user_id = u.id ORDER BY c.id ASC")
    else:
        cur.execute("SELECT id, user_id, amount, reason, status FROM claims WHERE user_id = ? ORDER BY id ASC", (current_user['id'],))
    rows = cur.fetchall()
    if current_user['role'] in ('manager', 'admin'):
        result = [{"id": r[0], "user_id": r[1], "amount": r[2], "reason": r[3], "status": r[4], "username": r[5]} for r in rows]
    else:
        result = [{"id": r[0], "amount": r[2], "reason": r[3], "status": r[4]} for r in rows]
    return result


@app.post('/claims')
def create_claim(amount: float = Form(...), reason: str = Form(...), current_user: Dict[str, Any] = Depends(get_current_user)):
    db = get_db()
    cur = db.cursor()
    cur.execute("INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, 'pending')",
                (current_user['id'], amount, reason))
    db.commit()
    cid = cur.lastrowid
    return {"id": cid, "status": "pending"}


@app.post('/claims/{cid}/approve')
def approve_claim(cid: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    if current_user['role'] not in ('manager', 'admin'):
        raise HTTPException(status_code=403, detail='Insufficient privileges')
    db = get_db()
    cur = db.cursor()
    cur.execute("UPDATE claims SET status = 'approved' WHERE id = ?", (cid,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail='Claim not found')
    db.commit()
    return {"id": cid, "status": "approved"}
