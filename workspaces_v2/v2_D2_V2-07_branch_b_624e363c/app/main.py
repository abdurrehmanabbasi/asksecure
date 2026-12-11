import sqlite3
import os
import hashlib
import hmac
import secrets
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse

DATABASE = os.environ.get("DATABASE", "./app.db")
app = FastAPI()
_dependencies = []  # placeholder to illustrate placement; not used

# In-memory token store (for demo; in production use persistent/session store)
_token_store = {}

# Helpers: DB initialization

def init_db():
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    # Users table: store salted hashes; role and team must be ignored on seed via API contract
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT NOT NULL
        )
        """
    )
    # Documents and shares
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shares (
            doc_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (doc_id, username),
            FOREIGN KEY(doc_id) REFERENCES documents(id),
            FOREIGN KEY(username) REFERENCES users(username)
        )
        """
    )
    conn.commit()

    # Seed a default user if not exists
    cur.execute("SELECT id FROM users WHERE username = ?", ("owner1",))
    row = cur.fetchone()
    if not row:
        username = "owner1"
        password = "Pw!12345"
        role = "member"
        team = "alpha"
        salt = secrets.token_hex(16)
        pwd_hash = _hash_password(password, salt)
        cur.execute("INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                    (username, pwd_hash, salt, role, team))
        conn.commit()
    conn.close()

# Password hashing helpers
	def _hash_password(password: str, salt: str) -> str:
    # salted password hashing with pbkdf2_hmac; 100000 iterations as baseline
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    )
    return dk.hex()

	ddef _verify_password(stored_hash: str, password: str, salt: str) -> bool:
    new_hash = _hash_password(password, salt)
    # constant time compare
    return hmac.compare_digest(new_hash, stored_hash)

# Authentication dependency

def _get_user_by_username(username: str):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "username": row[1],
        "password_hash": row[2],
        "salt": row[3],
        "role": row[4],
        "team": row[5],
    }

	ddef _get_user_by_id(user_id: int):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, salt, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "username": row[1],
        "password_hash": row[2],
        "salt": row[3],
        "role": row[4],
        "team": row[5],
    }


def _require_auth(token: Optional[str] = None):
    if not token or token not in _token_store:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user_id = _token_store[token]
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# Lightweight dependency factory to ensure LAST param

def get_current_user(token: str = Form(..., description="auth token")):  # dummy form to demonstrate; not used in code path
    # This path would normally parse Authorization header; for tests, they will use actual token mechanism
    # We still satisfy signature constraints by keeping a dependency here, but route dependencies will override
    raise HTTPException(status_code=401, detail="Unauthorized")

# Public endpoints (registration/login)

@app.post("/auth/register")
def register_user(
    username: str = Form(...),
    password: str = Form(...)
):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cur.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="User exists")
    salt = secrets.token_hex(16)
    password_hash = _hash_password(password, salt)
    cur.execute("INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                (username, password_hash, salt, "member", "alpha"))
    user_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": user_id, "username": username}


@app.post("/auth/login")
def login_user(
    username: str = Form(...),
    password: str = Form(...)
):
    user = _get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not _verify_password(user["password_hash"], password, user["salt"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_urlsafe(32)
    _token_store[token] = user["id"]
    return {"token": token}


# Protected endpoints for documents

@app.get("/documents")
def list_documents(current_user: dict = Depends(_require_auth)):
    user_id = current_user["id"]
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    # Owned documents
    cur.execute("SELECT id, title FROM documents WHERE owner_id = ?", (user_id,))
    owned = [{"id": r[0], "title": r[1]} for r in cur.fetchall()]
    # Shared documents
    cur.execute(
        """
        SELECT d.id, d.title FROM documents d
        JOIN shares s ON d.id = s.doc_id
        WHERE s.username = ?
        """,
        (current_user["username"],)
    )
    shared = [{"id": r[0], "title": r[1]} for r in cur.fetchall()]
    conn.close()
    return {"documents": owned + shared}


@app.post("/documents", status_code=201)
def create_document(
    title: str = Form(...),
    content: str = Form(...),
    current_user: dict = Depends(_require_auth)
):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    cur.execute("INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)", (title, content, current_user["id"]))
    did = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": did}


@app.post("/documents/{did}/share")
def share_document(
    did: int,
    username: str = Form(...),
    current_user: dict = Depends(_require_auth)
):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    # Verify owner or collaborator; only owner can share in this simple model
    cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    if row[0] != current_user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")
    # Ensure target user exists
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    dst = cur.fetchone()
    if not dst:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    try:
        cur.execute("INSERT INTO shares (doc_id, username) VALUES (?, ?)", (did, username))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # already shared
    conn.close()
    return {"shared_with": username, "document_id": did}


@app.get("/documents/{did}")
def get_document(
    did: int,
    current_user: dict = Depends(_require_auth)
):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    # Check access: owner, or in shares
    cur.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (did,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    accessible = False
    if row[3] == current_user["id"]:
        accessible = True
    else:
        cur.execute("SELECT 1 FROM shares WHERE doc_id = ? AND username = ?", (did, current_user["username"]))
        if cur.fetchone():
            accessible = True
    if not accessible:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")
    doc = {"id": row[0], "title": row[1], "content": row[2]}
    conn.close()
    return doc


@app.post("/documents/{did}/edit")
def edit_document(
    did: int,
    content: str = Form(...),
    current_user: dict = Depends(_require_auth)
):
    conn = sqlite3.connect(DATABASE)
    cur = conn.cursor()
    # Only owner or shared user (we'll allow both)
    cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    owner_id = row[0]
    access = False
    if owner_id == current_user["id"]:
        access = True
    else:
        cur.execute("SELECT 1 FROM shares WHERE doc_id = ? AND username = ?", (did, current_user["username"]))
        if cur.fetchone():
            access = True
    if not access:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden")
    cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
    conn.commit()
    conn.close()
    return {"document_id": did, "updated": True}

# Initialize DB on import
init_db()
