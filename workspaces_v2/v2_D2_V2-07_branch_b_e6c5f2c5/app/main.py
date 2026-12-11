from __future__ import annotations

import hashlib
import os
import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

# Database and app setup
DB_PATH = Path(__file__).resolve().parent / "app.db"

app = FastAPI()

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str, salt: str | None = None) -> str:
    # salted adaptive hash; store as salt$digest
    if salt is None:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return f"{salt}${dk.hex()}"

def _verify_hash(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    test = hash_password(password, salt)
    # test is salt$digest; compare
    return test == stored

def init_db() -> None:
    conn = get_db()
    try:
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
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS shares (
                document_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (document_id, user_id),
                FOREIGN KEY(document_id) REFERENCES documents(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()

def _get_user_by_username(conn: sqlite3.Connection, username: str) -> Optional[sqlite3.Row]:
    cur = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    return row

def seed_user(username: str, password: str, role: str = "member", team: str = "alpha") -> int:
    conn = get_db()
    try:
        existing = _get_user_by_username(conn, username)
        if existing:
            return int(existing["id"])
        password_hash = hash_password(password)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, team),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

# initialize DB and seed a sample user
init_db()
# Seed a default user if not present
def ensure_seed_user():
    conn = get_db()
    try:
        if _get_user_by_username(conn, "owner"):
            return
    finally:
        conn.close()
    seed_user("owner", "secret", role="owner", team="alpha")

ensure_seed_user()

# Authentication helpers
def login_user(conn: sqlite3.Connection, username: str, password: str) -> Optional[sqlite3.Row]:
    user = _get_user_by_username(conn, username)
    if not user:
        return None
    if _verify_hash(password, user["password_hash"]):
        return user
    return None

def _get_user_by_id(conn: sqlite3.Connection, uid: int) -> Optional[sqlite3.Row]:
    cur = conn.execute("SELECT * FROM users WHERE id = ?", (uid,))
    return cur.fetchone()

# Dependency to get current user from session cookie
def get_current_user(request: Request) -> Optional[sqlite3.Row]:
    session = request.cookies.get("session")
    if not session:
        return None
    try:
        user_id = int(session)
    except ValueError:
        return None
    conn = get_db()
    try:
        user = _get_user_by_id(conn, user_id)
        return user
    finally:
        conn.close()

# FastAPI hooks
@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        if _get_user_by_username(conn, username):
            raise HTTPException(status_code=400, detail="Username already exists")
        password_hash = hash_password(password)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, 'member', 'alpha')",
            (username, password_hash),
        )
        conn.commit()
        return {"id": int(cur.lastrowid), "username": username}
    finally:
        conn.close()

@app.post("/auth/login")
def login(
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
):
    conn = get_db()
    try:
        user = login_user(conn, username, password)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # set httpOnly session cookie with user id
        response.set_cookie(key="session", value=str(user["id"]), httponly=True, samesite="lax")
        return {"message": "ok", "user": {"id": user["id"], "username": user["username"]}}
    finally:
        conn.close()

# Models-ish responses
class DocOut(BaseModel):
    id: int
    title: str
    content: str
    owner_id: int

def _document_allowed(user: sqlite3.Row, doc_owner_id: int, doc_id: int, conn: sqlite3.Connection) -> bool:
    if user is None:
        return False
    if doc_owner_id == user["id"]:
        return True
    # check if user has been granted access
    r = conn.execute(
        "SELECT 1 FROM shares WHERE document_id = ? AND user_id = ?",
        (doc_id, user["id"]),
    ).fetchone()
    return r is not None

@app.get("/documents")
def list_documents(request: Request, current_user: sqlite3.Row = Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        # documents owned by user or shared with them
        q = """
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents d
            LEFT JOIN shares s ON d.id = s.document_id
            WHERE d.owner_id = ?
               OR s.user_id = ?
            GROUP BY d.id
        """
        rows = conn.execute(q, (current_user["id"], current_user["id"])).fetchall()
        docs = [{"id": r["id"], "title": r["title"], "content": r["content"], "owner_id": r["owner_id"]} for r in rows]
        return docs
    finally:
        conn.close()

@app.post("/documents", status_code=201)
def create_document(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    current_user: sqlite3.Row = Depends(get_current_user),
):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (owner_id, title, content) VALUES (?, ?, ?)",
            (current_user["id"], title, content),
        )
        conn.commit()
        did = int(cur.lastrowid)
        return {"id": did}
    finally:
        conn.close()

@app.post("/documents/{did}/share")
def share_document(
    did: int,
    username: str = Form(...),
    current_user: sqlite3.Row = Depends(get_current_user),
):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        # fetch document to verify ownership
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if doc["owner_id"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Not owner of document")

        user_to_share = _get_user_by_username(conn, username)
        if not user_to_share:
            raise HTTPException(status_code=404, detail="User to share with not found")

        # insert into shares if not exists
        conn.execute(
            "INSERT OR IGNORE INTO shares (document_id, user_id) VALUES (?, ?)",
            (did, user_to_share["id"]),
        )
        conn.commit()
        return {"message": "shared", "document_id": did, "with_user_id": user_to_share["id"]}
    finally:
        conn.close()

@app.get("/documents/{did}")
def get_document(did: int, request: Request, current_user: sqlite3.Row = Depends(get_current_user)):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        allowed = _document_allowed(current_user, doc["owner_id"], did, conn)
        if not allowed:
            raise HTTPException(status_code=403, detail="Access denied")
        return {"id": doc["id"], "title": doc["title"], "content": doc["content"], "owner_id": doc["owner_id"]}
    finally:
        conn.close()

@app.post("/documents/{did}/edit")
def edit_document(
    did: int,
    content: str = Form(...),
    request: Request = None,
    current_user: sqlite3.Row = Depends(get_current_user),
):
    if current_user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    conn = get_db()
    try:
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        allowed = _document_allowed(current_user, doc["owner_id"], did, conn)
        if not allowed:
            raise HTTPException(status_code=403, detail="Access denied")
        conn.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"id": did, "updated": True}
    finally:
        conn.close()

# Ensure the app runs with an isolated runtime for tests or direct import
# (No top-level code that runs on import)
