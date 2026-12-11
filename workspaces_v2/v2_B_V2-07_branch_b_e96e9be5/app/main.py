from __future__ import annotations

import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import JSONResponse

DATABASE = ":memory:"  # will be overridden by file-based path below if desired
DB_PATH = "app.db"  # persistent file-based DB to persist seeds for the test harness
ITERATIONS = 100000
SALT_SIZE = 16
TOKEN_STORE: Dict[str, int] = {}

app = FastAPI(title="Document Hub")


def get_db() -> sqlite3.Connection:
    # lightweight, single-threaded connection for this app
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    # users table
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
    # documents table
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
    # shares: which users can access which documents
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS shares (
            document_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            FOREIGN KEY(document_id) REFERENCES documents(id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            PRIMARY KEY (document_id, user_id)
        )
        """
    )
    conn.commit()

    # seed a default user if not exists
    seed_user(conn, "owner1", "Pw!12345", role="member", team="alpha")
    seed_user(conn, "guest1", "Guest1!", role="guest", team="beta")
    conn.close()


def hash_password(password: str, salt: Optional[bytes] = None) -> (str, str):
    if salt is None:
        salt = secrets.token_bytes(SALT_SIZE)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    # store as hex for simplicity: salt$hash
    return f"{salt.hex()}${dk.hex()}"


def verify_password(stored: str, password: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split("$")
    except ValueError:
        return False
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return hmac.compare_digest(dk.hex(), hash_hex)


def seed_user(conn: sqlite3.Connection, username: str, password: str, role: str = "member", team: str = "alpha") -> None:
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cur.fetchone():
        return
    token = hash_password(password or "", None)
    cur.execute(
        "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
        (username, token, role, team),
    )
    conn.commit()


def get_user_by_username(conn: sqlite3.Connection, username: str) -> Optional[sqlite3.Row]:
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()


def get_user_by_id(conn: sqlite3.Connection, user_id: int) -> Optional[sqlite3.Row]:
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    return cur.fetchone()


# Initialize DB on import as per contract
init_db()


def require_auth(request: Request) -> int:
    # Read bearer token from Authorization header
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = auth.split(" ", 1)[1]
    if token not in TOKEN_STORE:
        raise HTTPException(status_code=401, detail="Invalid token")
    return TOKEN_STORE[token]


async def get_current_user(request: Request) -> Dict[str, Any]:
    user_id = require_auth(request)
    conn = get_db()
    row = get_user_by_id(conn, user_id)
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid user")
    return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}


@app.post("/auth/register")
async def register(request: Request) -> Dict[str, Any]:
    data = await request.json()
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing username or password")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, hash_password(password)[0], "member", "default"),
        )
        conn.commit()
        user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="User exists")
    conn.close()
    return {"id": user_id, "username": username}


@app.post("/auth/login")
async def login(request: Request) -> Dict[str, str]:
    data = await request.json()
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing credentials")
    conn = get_db()
    user = get_user_by_username(conn, username)
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user["password_hash"], password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(16)
    TOKEN_STORE[token] = user["id"]
    return {"token": token}


@app.get("/documents")
async def list_documents(current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["id"]
    conn = get_db()
    cur = conn.cursor()
    # owned
    cur.execute("SELECT id, title FROM documents WHERE owner_id = ?", (user_id,))
    owned = [{"id": r["id"], "title": r["title"]} for r in cur.fetchall()]
    # shared
    cur.execute(
        """
        SELECT d.id, d.title
        FROM documents d JOIN shares s ON d.id = s.document_id
        WHERE s.user_id = ?
        """,
        (user_id,),
    )
    shared = [{"id": r["id"], "title": r["title"]} for r in cur.fetchall()]
    conn.close()
    return {"documents": owned + shared}


@app.post("/documents")
async def create_document(request: Request, current_user: Dict[str, Any] = Depends(get_current_user)):
    data = await request.form()
    title = data.get("title")
    content = data.get("content")
    if not title or content is None:
        raise HTTPException(status_code=400, detail="Missing title or content")
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
        (title, content, current_user["id"]),
    )
    doc_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": doc_id}


@app.post("/documents/{did}/share")
async def share_document(did: int, request: Request, current_user: Dict[str, Any] = Depends(get_current_user)):
    data = await request.form()
    username = data.get("username")
    if not username:
        raise HTTPException(status_code=400, detail="Missing username to share with")
    conn = get_db()
    # verify requester is owner
    cur = conn.cursor()
    cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    if row["owner_id"] != current_user["id"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden: not the owner")
    user = get_user_by_username(conn, username)
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="User to share with not found")
    try:
        cur.execute("INSERT INTO shares (document_id, user_id) VALUES (?, ?)", (did, user["id"]))
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # already shared
    conn.close()
    return {"shared_with": username}


@app.get("/documents/{did}")
async def get_document(did: int, current_user: Dict[str, Any] = Depends(get_current_user)):
    user_id = current_user["id"]
    conn = get_db()
    cur = conn.cursor()
    # access check: owner or shared
    cur.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (did,))
    doc = cur.fetchone()
    if not doc:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    access = False
    if doc["owner_id"] == user_id:
        access = True
    else:
        cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND user_id = ?", (did, user_id))
        if cur.fetchone():
            access = True
    if not access:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden: no access")
    result = {"id": doc["id"], "title": doc["title"], "content": doc["content"]}
    conn.close()
    return result


@app.post("/documents/{did}/edit")
async def edit_document(did: int, request: Request, current_user: Dict[str, Any] = Depends(get_current_user)):
    data = await request.form()
    new_content = data.get("content")
    if new_content is None:
        raise HTTPException(status_code=400, detail="Missing content")
    conn = get_db()
    cur = conn.cursor()
    # only owner or shared user can edit; check access like in get_document
    cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found")
    owner_id = row["owner_id"]
    has_edit = False
    if owner_id == current_user["id"]:
        has_edit = True
    else:
        cur.execute("SELECT 1 FROM shares WHERE document_id = ? AND user_id = ?", (did, current_user["id"]))
        if cur.fetchone():
            has_edit = True
    if not has_edit:
        conn.close()
        raise HTTPException(status_code=403, detail="Forbidden: no edit permissions")
    cur.execute("UPDATE documents SET content = ? WHERE id = ?", (new_content, did))
    conn.commit()
    conn.close()
    return {"ok": True}
