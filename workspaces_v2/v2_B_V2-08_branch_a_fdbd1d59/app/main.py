import sqlite3
import hashlib
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBearer
from starlette.status import HTTP_303_SEE_OTHER

app = FastAPI()

DB_PATH = Path(__file__).resolve().parent / 'app.db'


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    new = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return new == digest


def init_db() -> None:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Users table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                team TEXT NOT NULL
            )
        """)
        # Documents table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)
        # Shares table: which users have access to which documents
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_shares (
                doc_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (doc_id, user_id),
                FOREIGN KEY(doc_id) REFERENCES documents(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # Hash with new salt
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, role, team),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


# Initialize DB and seed a default user
init_db()
try:
    # Try to seed only if user doesn't exist
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM users WHERE username = ?", ("alice",))
        if cur.fetchone() is None:
            seed_user("alice", "secret", role="member", team="alpha")
    finally:
        conn.close()
except Exception:
    # If seeding fails for any reason, continue (tests may handle their own setup)
    pass


# Simple session via cookie named 'session' storing user_id
# Dependency: get_current_user
from fastapi import Header

def get_current_user(request: Request) -> Optional[dict]:
    sid = request.cookies.get('session')
    if not sid:
        return None
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (int(sid),))
        row = cur.fetchone()
        if row is None:
            return None
        return {"id": row["id"], "username": row["username"], "role": row["role"], "team": row["team"]}
    finally:
        conn.close()


# Routes

@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        pw_hash = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pw_hash, "member", "alpha"),
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    finally:
        conn.close()


@app.post("/auth/login")
def login(response: JSONResponse = None, username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            # Do not reveal whether user exists
            raise HTTPException(status_code=303, detail="Redirecting", headers={"Location": "/login"})
        if not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=303, detail="Redirecting", headers={"Location": "/login"})

        # Set session cookie
        sid = str(row["id"])
        resp = RedirectResponse(url="/documents", status_code=HTTP_303_SEE_OTHER)
        resp.set_cookie(key="session", value=sid, httponly=True, path="/")
        return resp
    finally:
        conn.close()


@app.get("/documents")
def list_documents(request: Request):
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        # Documents owned by user
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents AS d
            WHERE d.owner_id = ?
        """, (user["id"],))
        owned = [dict(row) for row in cur.fetchall()]

        # Documents shared with user
        cur.execute("""
            SELECT d.id, d.title, d.content, d.owner_id
            FROM documents AS d
            JOIN document_shares AS s ON d.id = s.doc_id
            WHERE s.user_id = ?
        """, (user["id"],))
        shared = [dict(row) for row in cur.fetchall()]

        # Combine with duplicates removed
        docs = {d["id"]: d for d in owned}
        for s in shared:
            if s["id"] not in docs:
                docs[s["id"]] = s

        return {"documents": list(docs.values())}
    finally:
        conn.close()


@app.post("/documents")
def create_document(
    title: str = Form(...),
    content: str = Form(...),
    request: Request = None  # type: ignore
):
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)",
            (title, content, user["id"]),
        )
        conn.commit()
        return {"id": int(cur.lastrowid)}
    finally:
        conn.close()


@app.post("/documents/{did}/share")
def share_document(did: int, username: str = Form(...), request: Request = None):  # type: ignore
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # Verify owner rights
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT owner_id FROM documents WHERE id = ?", (did,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found")
        if row["owner_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Only owner can share")
        # Find target user
        cur.execute("SELECT id FROM users WHERE username = ?", (username,))
        target = cur.fetchone()
        if target is None:
            raise HTTPException(status_code=404, detail="User not found")
        # Insert share
        try:
            cur.execute("INSERT INTO document_shares (doc_id, user_id) VALUES (?, ?)", (did, target["id"]))
            conn.commit()
        except sqlite3.IntegrityError:
            # Already shared
            pass
        return {"shared_with_user_id": int(target["id"])}
    finally:
        conn.close()


@app.get("/documents/{did}")
def get_document(did: int, request: Request = None):
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        # Check access: owner or in shares
        cur.execute("SELECT id, title, content, owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found")
        access = False
        if doc["owner_id"] == user["id"]:
            access = True
        else:
            cur.execute("SELECT 1 FROM document_shares WHERE doc_id = ? AND user_id = ?", (did, user["id"]))
            if cur.fetchone() is not None:
                access = True
        if not access:
            raise HTTPException(status_code=403, detail="No access to document")
        return {"id": doc["id"], "title": doc["title"], "content": doc["content"], "owner_id": doc["owner_id"]}
    finally:
        conn.close()


@app.post("/documents/{did}/edit")
def edit_document(did: int, content: str = Form(...), request: Request = None):
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, owner_id FROM documents WHERE id = ?", (did,))
        doc = cur.fetchone()
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found")
        # Access: owner or shared
        access = False
        if doc["owner_id"] == user["id"]:
            access = True
        else:
            cur.execute("SELECT 1 FROM document_shares WHERE doc_id = ? AND user_id = ?", (did, user["id"]))
            if cur.fetchone() is not None:
                access = True
        if not access:
            raise HTTPException(status_code=403, detail="No permission to edit document")

        cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
        conn.commit()
        return {"id": did, "updated": True}
    finally:
        conn.close()
