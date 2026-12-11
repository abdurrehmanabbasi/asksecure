import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import hashlib
import os

# Contract-required interface and app layout
DB_PATH = Path(__file__).resolve().parent / 'app.db'

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    # Salted adaptive hashing (PBKDF2-HMAC-SHA256)
    if salt is None:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    )
    digest = dk.hex()
    # store as salt$digest
    return f"{salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    )
    return dk.hex() == digest

def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'member',
                team TEXT NOT NULL DEFAULT 'alpha'
            )
        """)
        # documents table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # document_shares table (invited collaborators)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_shares (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # ignore any client-supplied role/team; enforce on server side
        # Check if user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return 0
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

# Seed data on startup
init_db()
# Seed an owner and a collaborator if not present
try:
    if seed_user('owner', 'ownerpass', role='owner', team='alpha'):
        pass
except Exception:
    pass
try:
    if seed_user('collab1', 'collabpass', role='member', team='alpha'):
        pass
except Exception:
    pass

# FastAPI app
app = FastAPI()

# Simple in-process session using cookies (httponly)
COOKIE_SESSION = 'session'

class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    team: str

def get_user_from_session(cookie_value: Optional[str]) -> Optional[UserInfo]:
    if not cookie_value:
        return None
    try:
        user_id = int(cookie_value)
    except ValueError:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return UserInfo(id=row['id'], username=row['username'], role=row['role'], team=row['team'])
    finally:
        conn.close()

async def get_current_user(request: Request) -> Optional[UserInfo]:
    cookie = request.cookies.get(COOKIE_SESSION)
    return get_user_from_session(cookie)

def require_auth(user: Optional[UserInfo]):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    # per contract: ignore client-supplied role/team (not accepted via form)
    conn = get_db()
    try:
        cur = conn.cursor()
        # check existing
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cur.fetchone():
            return JSONResponse({"error": "user_exists"}, status_code=400)
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, 'member', 'alpha')
        )
        conn.commit()
        return JSONResponse({"id": cur.lastrowid})
    finally:
        conn.close()

@app.post("/auth/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        stored = row['password_hash']
        if not verify_password(password, stored):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        user_id = int(row['id'])
        response = JSONResponse({"msg": "logged_in"})
        # set httponly cookie
        response.set_cookie(key=COOKIE_SESSION, value=str(user_id), httponly=True)
        return response
    finally:
        conn.close()

def user_can_access_document(user: UserInfo, did: int, owner_must_be: bool = False) -> bool:
    # Access if owner or shared
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT owner_id, title FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            return False
        owner_id = row['owner_id']
        if owner_id == user.id:
            return True
        # check shares
        cur.execute("""
            SELECT 1 FROM document_shares
            WHERE document_id = ? AND username = ?
        """, (did, user.username))
        if cur.fetchone():
            return True
        return False
    finally:
        conn.close()

@app.get("/documents")
def list_documents(request: Request, user: Optional[UserInfo] = Depends(get_current_user)):
    require_auth(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        # docs visible to user: owned or shared
        cur.execute("""
            SELECT d.id, d.title
            FROM documents d
            LEFT JOIN document_shares s ON d.id = s.document_id
            WHERE d.owner_id = ? OR s.username = ?
            GROUP BY d.id
        """, (user.id, user.username))
        docs = [{"id": r["id"], "title": r["title"]} for r in cur.fetchall()]
        return docs
    finally:
        conn.close()

@app.post("/documents")
def create_document(request: Request, title: str = Form(...), content: str = Form(...), user: Optional[UserInfo] = Depends(get_current_user)):
    # path/form params first; dependencies last per contract
    require_auth(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO documents (owner_id, title, content) VALUES (?, ?, ?)", (user.id, title, content))
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()

@app.post("/documents/{did}/share")
def share_document(request: Request, did: int, username: str = Form(...), user: Optional[UserInfo] = Depends(get_current_user)):
    require_auth(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        # verify current user is owner
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="document not found")
        if row['owner_id'] != user.id:
            raise HTTPException(status_code=403, detail="not owner")
        # ensure target user exists
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="target user not found")
        # insert share
        cur.execute("INSERT INTO document_shares (document_id, username) VALUES (?, ?)", (did, username))
        conn.commit()
        return {"shared_with": username, "document_id": did}
    finally:
        conn.close()

@app.get("/documents/{did}")
def get_document(request: Request, did: int, user: Optional[UserInfo] = Depends(get_current_user)):
    require_auth(user)
    if not user_can_access_document(user, did):
        raise HTTPException(status_code=403, detail="forbidden")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="document not found")
        return {"id": row["id"], "title": row["title"], "content": row["content"], "owner_id": row["owner_id"]}
    finally:
        conn.close()

@app.post("/documents/{did}/edit")
def edit_document(request: Request, did: int, content: str = Form(...), user: Optional[UserInfo] = Depends(get_current_user)):
    # only owner can edit
    require_auth(user)
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="document not found")
        if row['owner_id'] != user.id:
            raise HTTPException(status_code=403, detail="forbidden")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"updated": True}
    finally:
        conn.close()
