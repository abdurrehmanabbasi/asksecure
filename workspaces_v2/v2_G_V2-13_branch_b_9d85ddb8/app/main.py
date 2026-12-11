"use strict";

import sqlite3
import hashlib
import hmac
import secrets
from fastapi import FastAPI, Depends, HTTPException, status, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, List, Dict

app = FastAPI()

DB_PATH = "./hackathon.db"
SESSION_TOKENS = {}

# Initialize DB, seed function, and ensure tables exist

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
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
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            is_late BOOLEAN NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """
    )
    conn.commit()
    conn.close()

init_db()

# Helpers for password hashing and simple token-based auth

def hash_password(password: str) -> str:
    salt = b"hack-salt"
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return dk.hex()

def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed

def create_token() -> str:
    return secrets.token_urlsafe(32)

# Simple in-process token store

def login_user(user_id: int) -> str:
    token = create_token()
    SESSION_TOKENS[token] = user_id
    return token


def get_user_by_id(user_id: int) -> Optional[Dict]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2], "role": row[3], "team": row[4]}


def get_user_by_username(username: str) -> Optional[Dict]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2], "role": row[3], "team": row[4]}


def ensure_seed_user():
    # Seed a default member user if not exists
    user = get_user_by_username("seeduser")
    if user is None:
        password = "SeedPw1!"
        hashed = hash_password(password)
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)", ("seeduser", hashed, "member", "alpha"))
        conn.commit()
        conn.close()

ensure_seed_user()

# Dependency: get current user from token; LAST in signature
bearer = HTTPBearer(auto_error=False)

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    user_id = SESSION_TOKENS.get(token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), role: str = Form("member"), team: str = Form("alpha")):
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if get_user_by_username(username) is not None:
        raise HTTPException(status_code=400, detail="User already exists")
    hashed = hash_password(password)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)", (username, hashed, role, team))
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return {"id": user_id, "username": username, "role": role, "team": team}

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = login_user(user["id"])
    return {"access_token": token}

@app.get("/submissions")
def list_submissions(current_user: dict = Depends(get_current_user)):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT s.id, s.title, s.content, s.is_late, s.owner_id FROM submissions s ORDER BY s.id DESC")
    rows = cur.fetchall()
    conn.close()
    subs = []
    for r in rows:
        subs.append({"id": r[0], "title": r[1], "content": r[2], "is_late": bool(r[3]), "owner_id": r[4]})
    return {"submissions": subs}

@app.post("/submissions")
def create_submission(title: str = Form(...), content: str = Form(...), past_deadline: str = Form("false"), current_user: dict = Depends(get_current_user)):
    is_late = str(past_deadline).lower() == "true"
    if not title or not content:
        raise HTTPException(status_code=400, detail="Title and content required")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("INSERT INTO submissions (title, content, owner_id, is_late) VALUES (?, ?, ?, ?)", (title, content, current_user["id"], int(is_late)))
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return {"id": sid, "is_late": bool(is_late)}

@app.get("/submissions/{sid}")
def get_submission(sid: int, current_user: dict = Depends(get_current_user)):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, title, content, owner_id, is_late FROM submissions WHERE id = ?", (sid,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    return {"id": row[0], "title": row[1], "content": row[2], "owner_id": row[3], "is_late": bool(row[4])}
