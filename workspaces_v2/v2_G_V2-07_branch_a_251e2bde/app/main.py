"""
Compact FastAPI + SQLite app implementing a document hub with:
- Users can register and login
- Owners can create documents and share with invited collaborators
- Collaborators can view shared documents but cannot edit

Database schema (SQLite via stdlib sqlite3):
- users(id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password_hash TEXT, role TEXT, team TEXT)
- documents(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, content TEXT, owner_id INTEGER, FOREIGN KEY(owner_id) REFERENCES users(id))
- shares(document_id INTEGER, username TEXT, PRIMARY KEY(document_id, username), FOREIGN KEY(document_id) REFERENCES documents(id))

Security:
- Passwords hashed with pbkdf2_hmac sha256
- Simple token-based auth using Authorization: Bearer <token>
- Tokens persisted in-memory for the process run

Notes:
- init_db() is called on import to ensure tables exist and seed a sample user
- Route parameters with Depends(...) are placed LAST per contract guidance
"""

import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, List, Dict

from fastapi import FastAPI, Depends, HTTPException, status, Form

# In-memory token store: token -> username
_tokens: Dict[str, str] = {}

DATABASE = "./db.sqlite3"  # lightweight file-based SQLite

app = FastAPI()


def get_db():
    # Simple context-like generator; caller uses with sqlite3.connect(DATABASE) as conn:
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[bytes] = None) -> (str, bytes):
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return dk.hex(), salt


def verify_password(password: str, stored_hash_hex: str, salt: bytes) -> bool:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return hmac.compare_digest(dk.hex(), stored_hash_hex)


def init_db():
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt BLOB NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS shares (
                document_id INTEGER,
                username TEXT,
                PRIMARY KEY(document_id, username),
                FOREIGN KEY(document_id) REFERENCES documents(id),
                FOREIGN KEY(username) REFERENCES users(username)
            );
            """
        )
        conn.commit()

        # Seed a default owner if not exists
        cur.execute("SELECT id FROM users WHERE username = ?", ("alice",))
        row = cur.fetchone()
        if row is None:
            password = "secret"
            pw_hash, salt = hash_password(password)
            cur.execute(
                "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                ("alice", pw_hash, salt, "owner", "alpha"),
            )
            conn.commit()


def get_user_by_username(username: str) -> Optional[sqlite3.Row]:
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        return cur.fetchone()


def create_user(username: str, password: str, role: str = "member", team: str = "alpha") -> Dict:
    pw_hash, salt = hash_password(password)
    with get_db() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                (username, pw_hash, salt, role, team),
            )
            conn.commit()
            return {"username": username, "role": role, "team": team}
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")


def login_user(username: str, password: str) -> Optional[str]:
    user = get_user_by_username(username)
    if not user:
        return None
    salt = user["salt"]
    if verify_password(password, user["password_hash"], salt):
        token = secrets.token_hex(16)
        _tokens[token] = username
        return token
    return None


def get_current_user(token: str = None) -> Dict:
    if not token or token not in _tokens:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    username = _tokens[token]
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return {"id": user["id"], "username": user["username"], "role": user["role"], "team": user["team"]}


# Dependency that expects a token via header: Authorization: Bearer <token>
from fastapi import Header


def auth_dep(Authorization: Optional[str] = Header(None)) -> Dict:
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    token = Authorization.split(" ")[1]
    return get_current_user(token)


# Initialize DB on import
init_db()


@app.post("/auth/register")
async def register(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User exists")
    create_user(username, password)
    return {"status": "registered", "username": username}


@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    token = login_user(username, password)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return {"token": token}


@app.get("/documents")
async def list_documents(current_user: Dict = Depends(auth_dep)):
    with get_db() as conn:
        cur = conn.cursor()
        # Owned by user
        cur.execute("SELECT id, title, content FROM documents WHERE owner_id = (SELECT id FROM users WHERE username = ?)", (current_user["username"],))
        owned = [dict(row) for row in cur.fetchall()]
        # Shared with user
        cur.execute(
            """
            SELECT d.id, d.title, d.content
            FROM documents d JOIN shares s ON d.id = s.document_id
            WHERE s.username = ?
            """,
            (current_user["username"],),
        )
        shared = [dict(row) for row in cur.fetchall()]
    docs = owned + shared
    return [{"id": d["id"], "title": d["title"], "content": d["content"]} for d in docs]


@app.post("/documents")
async def create_document(
    title: str = Form(...),
    content: str = Form(...),
    current_user: Dict = Depends(auth_dep),
):
    with get_db() as conn:
        cur = conn.cursor()
        # Owner is current_user; fetch id
        cur.execute("SELECT id FROM users WHERE username = ?", (current_user["username"],))
        row = cur.fetchone()
        owner_id = row["id"]
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)", (title, content, owner_id)
        )
        did = cur.lastrowid
        conn.commit()
    return {"id": did}


@app.post("/documents/{did}/share")
async def share_document(
    did: int,
    username: str = Form(...),
    current_user: Dict = Depends(auth_dep),
):
    with get_db() as conn:
        cur = conn.cursor()
        # Verify owner
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        # Check current_user is owner
        cur.execute("SELECT id FROM users WHERE username = ?", (current_user["username"],))
        owner_row = cur.fetchone()
        if owner_row["id"] != doc["owner_id"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not owner")
        # Ensure user exists
        cur.execute("SELECT 1 FROM users WHERE username = ?", (username,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User to share with not found")
        cur.execute("INSERT OR IGNORE INTO shares (document_id, username) VALUES (?, ?)", (did, username))
        conn.commit()
    return {"status": "shared", "document_id": did, "with": username}


@app.get("/documents/{did}")
async def read_document(did: int, current_user: Dict = Depends(auth_dep)):
    with get_db() as conn:
        cur = conn.cursor()
        # Check permissions: owner or in shares
        cur.execute(
            "SELECT d.id, d.title, d.content, d.owner_id FROM documents d WHERE d.id = ?",
            (did,),
        )
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        # is owner?
        cur.execute("SELECT username FROM users WHERE id = ?", (doc["owner_id"],))
        owner_user = cur.fetchone()?  # type: ignore
        is_owner = owner_user["username"] == current_user["username"]
        if not is_owner:
            # check share
            cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND username = ?", (did, current_user["username"]))
            if cur.fetchone() is None:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        return {"id": doc["id"], "title": doc["title"], "content": doc["content"]}


@app.post("/documents/{did}/edit")
async def edit_document(
    did: int,
    content: str = Form(...),
    current_user: Dict = Depends(auth_dep),
):
    with get_db() as conn:
        cur = conn.cursor()
        # Only owner can edit
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        cur.execute("SELECT username FROM users WHERE id = ?", (row["owner_id"] ,))
        owner = cur.fetchone()
        if owner["username"] != current_user["username"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can edit")
        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
    return {"status": "updated", "document_id": did}
