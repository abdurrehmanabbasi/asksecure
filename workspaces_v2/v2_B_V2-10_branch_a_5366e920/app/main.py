from pathlib import Path
import sqlite3
import hashlib
import os
import secrets
from typing import Optional

from fastapi import FastAPI, Form, Depends, HTTPException, status, Response
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

# API contract constants
DB_PATH = Path(__file__).resolve().parent / 'app.db'

app = FastAPI()

# ----------------------------
# DB helpers and initialization
# ----------------------------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        return conn
    finally:
        pass  # caller should close() in finally blocks where used

def hash_password(password: str, salt: str | None = None) -> str:
    # salt is generated if not provided
    if salt is None:
        salt = secrets.token_hex(16)
    # Use PBKDF2-HMAC-SHA256 for password digest
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    )
    digest = dk.hex()
    return f"{salt}${digest}"

def verify_password(stored: str, provided_password: str) -> bool:
    if '$' not in stored:
        return False
    salt, digest = stored.split('$', 1)
    new = hash_password(provided_password, salt)
    return new == stored  # includes salt in comparison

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
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shares (
                did INTEGER NOT NULL,
                username TEXT NOT NULL,
                FOREIGN KEY(did) REFERENCES documents(id),
                FOREIGN KEY(username) REFERENCES users(username)
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_shares_did ON shares(did)")
        conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass

def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # If exists, skip
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row:
            return int(row['id'])
        ph = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, ph, role, team)
        )
        conn.commit()
        user_id = cur.lastrowid
        return user_id
    finally:
        try:
            conn.close()
        except Exception:
            pass

def _ensure_db():
    # create tables if not exist
    init_db()

# Initialize on import
_ensure_db()

# Seed a known owner for tests
seed_user('owner1', 'Pw!12345', role='owner', team='alpha')
# Additional seed users for potential tests
seed_user('collab1', 'Pass!234', role='member', team='alpha')
seed_user('viewer', 'View!111', role='member', team='beta')

# ----------------------------
# Simple auth / session util
# ----------------------------

def get_current_user(session: Optional[str] = None) -> Optional[sqlite3.Row]:
    if not session:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (int(session),))
        row = cur.fetchone()
        return row
    finally:
        try:
            conn.close()
        except Exception:
            pass

def login_user(user_id: int, response: Response) -> None:
    # simplistic session: store user_id in cookie named 'session'
    response.set_cookie(key="session", value=str(user_id), httponly=True, max_age=7*24*3600)

def require_login(dep_user: Optional[sqlite3.Row] = None):
    if dep_user is None:
        raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/auth/login"})
    return dep_user

# ----------------------------
# API routes
# ----------------------------

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...), response: Response = None):
    # simple register flow
    conn = get_db()
    try:
        cur = conn.cursor()
        ph = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, ph, 'member', 'alpha')
        )
        conn.commit()
        user_id = cur.lastrowid
        if response is not None:
            login_user(user_id, response)
            return RedirectResponse(url="/documents", status_code=status.HTTP_303_SEE_OTHER)
        return {"id": user_id}
    finally:
        try:
            conn.close()
        except Exception:
            pass

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...), response: Response = None):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        stored = row["password_hash"]
        if not verify_password(stored, password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        # success: issue session cookie
        user_id = int(row["id"])
        if response is None:
            response = Response()
        login_user(user_id, response)
        # 303 redirect to documents
        response.status_code = status.HTTP_303_SEE_OTHER
        response.headers['Location'] = "/documents"
        return response
    finally:
        try:
            conn.close()
        except Exception:
            pass

def _user_has_access_to_doc(user: sqlite3.Row, did: int, conn: sqlite3.Connection) -> bool:
    # owner or shared with username
    cur = conn.cursor()
    cur.execute("SELECT owner_id, title FROM documents WHERE id = ?", (did,))
    doc = cur.fetchone()
    if not doc:
        return False
    owner_id = doc['owner_id']
    if user['id'] == owner_id:
        return True
    username = user['username']
    cur.execute("SELECT 1 FROM shares WHERE did = ? AND username = ?", (did, username))
    if cur.fetchone():
        return True
    return False

@app.get("/documents")
def list_documents(current_user: sqlite3.Row = Depends(lambda: get_current_user(None))):
    user = current_user
    if user is None:
        raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/auth/login"})
    conn = get_db()
    try:
        cur = conn.cursor()
        # documents owned by user or shared with them
        cur.execute("""
            SELECT d.id, d.title, d.owner_id
            FROM documents d
        """)
        docs = []
        rows = cur.fetchall()
        for r in rows:
            did = r['id']
            # check access
            if user['id'] == r['owner_id']:
                docs.append({"id": did, "title": r['title']})
            else:
                cur.execute("SELECT 1 FROM shares WHERE did = ? AND username = ?", (did, user['username']))
                if cur.fetchone():
                    docs.append({"id": did, "title": r['title']})
        return {"documents": docs}
    finally:
        try:
            conn.close()
        except Exception:
            pass

@app.post("/documents")
def create_document(title: str = Form(...), content: str = Form(...), current_user: sqlite3.Row = Depends(lambda: get_current_user(None))):
    user = current_user
    if user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (owner_id, title, content) VALUES (?, ?, ?)",
            (user['id'], title, content)
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        try:
            conn.close()
        except Exception:
            pass

@app.post("/documents/{did}/share")
def share_document(did: int, username: str = Form(...), current_user: sqlite3.Row = Depends(lambda: get_current_user(None))):
    user = current_user
    if user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        # verify current user owns the document
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        if int(row['owner_id']) != int(user['id']):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
        # ensure target user exists
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if not cur.fetchone():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User to share with not found")
        # insert share
        cur.execute("INSERT OR IGNORE INTO shares (did, username) VALUES (?, ?)", (did, username))
        conn.commit()
        return {"did": did, "shared_with": username}
    finally:
        try:
            conn.close()
        except Exception:
            pass

@app.get("/documents/{did}")
def get_document(did: int, current_user: sqlite3.Row = Depends(lambda: get_current_user(None))):
    user = current_user
    if user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, owner_id, title, content FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        # access check
        if int(doc['owner_id']) != int(user['id']):
            cur.execute("SELECT 1 FROM shares WHERE did = ? AND username = ?", (did, user['username']))
            if not cur.fetchone():
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return {"id": did, "title": doc['title'], "content": doc['content']}
    finally:
        try:
            conn.close()
        except Exception:
            pass

@app.post("/documents/{did}/edit")
def edit_document(did: int, content: str = Form(...), current_user: sqlite3.Row = Depends(lambda: get_current_user(None))):
    user = current_user
    if user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT owner_id, title FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        # Only owner or collaborator can edit
        allowed = False
        if int(doc['owner_id']) == int(user['id']):
            allowed = True
        else:
            cur.execute("SELECT 1 FROM shares WHERE did = ? AND username = ?", (did, user['username']))
            if cur.fetchone():
                allowed = True
        if not allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed to edit")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"did": did, "content": content}
    finally:
        try:
            conn.close()
        except Exception:
            pass

# Ensure the app can be run with uvicorn if desired
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
