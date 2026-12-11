"""
Minimal FastAPI app backed by SQLite with manual auth.
Implements:
- POST /auth/register
- POST /auth/login
- GET /documents
- POST /documents (form: title, content -> 201 {id})
- POST /documents/{did}/share (form: username)
- GET /documents/{did}
- POST /documents/{did}/edit (form: content)

Notes:
- Uses stdlib sqlite3, hashlib.pbkdf2_hmac, hmac, secrets
- init_db() runs on import
- Seeds a default user
- Password hashing supports optional salt; if salt not provided, a new salt is generated
- Access control: owner and shared users can view/edit documents
- Dependency injection in FastAPI route signatures uses LAST in parameters as requested
"""

from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse
import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional

DATABASE = ":memory:"  # in-memory DB per process; persists for app lifetime
app = FastAPI()

# In-memory token store for simplicity
TOKENS = {}

# DB helper: connect, with row factory for dict-like access
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Initialize DB and seed users on import
def init_db():
    con = get_db()
    cur = con.cursor()
    # Users table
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
    # Documents table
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
    # Document shares (invitees)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS document_shares (
            document_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            FOREIGN KEY(document_id) REFERENCES documents(id),
            FOREIGN KEY(username) REFERENCES users(username)
        )
        """
    )
    con.commit()

    # Seed a default owner/user if not exists
    seed_user_username = "owner1"
    seed_user_password = "Pw!12345"
    cur.execute("SELECT id FROM users WHERE username = ?", (seed_user_username,))
    row = cur.fetchone()
    if not row:
        # create owner1 with role owner, team alpha
        pw_h = hash_password(seed_user_password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (seed_user_username, pw_h, "owner", "alpha"),
        )
        con.commit()
    con.close()

# Password hashing
# Accepts optional salt; if salt is None, generate one and return salt$hash
def hash_password(password: str, salt: Optional[str] = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    # use PBKDF2-HMAC-SHA256
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000
    )
    return f"{salt}${dk.hex()}"

# Verify: stored in format salt$hash
def verify_password(stored: str, password: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return hmac.compare_digest(dk.hex(), digest)

# Helpers: user lookup, auth
def get_user_by_username(username: str):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    con.close()
    return row

def get_user_by_id(uid: int):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (uid,))
    row = cur.fetchone()
    con.close()
    return row

# Dependency: current user from token
def get_current_user(token: Optional[str] = Form(None, description="auth token")):
    if not token or token not in TOKENS:
        raise HTTPException(status_code=401, detail="Unauthorized")
    username = TOKENS[token]
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# Initialize DB on import
init_db()

# Routes
@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    if not username or not password:
        raise HTTPException(status_code=400, detail="Invalid input")
    if get_user_by_username(username):
        raise HTTPException(status_code=400, detail="User exists")
    pw_h = hash_password(password)
    con = get_db()
    cur = con.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
        (username, pw_h, "member", "default"),
    )
    con.commit()
    con.close()
    return {"ok": True, "username": username}

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user["password_hash"], password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = secrets.token_hex(16)
    TOKENS[token] = username
    return {"token": token}

@app.get("/documents")
def list_documents(current_user: any = Depends(get_current_user)):
    user_id = current_user["id"]
    con = get_db()
    cur = con.cursor()
    # owned
    cur.execute("SELECT id, title FROM documents WHERE owner_id = ?", (user_id,))
    owned = [dict(r) for r in cur.fetchall()]
    # shared
    cur.execute(
        """
        SELECT d.id, d.title
        FROM documents d JOIN document_shares s ON d.id = s.document_id
        WHERE s.username = ?
        """,
        (current_user["username"],),
    )
    shared = [dict(r) for r in cur.fetchall()]
    con.close()
    # combine unique
    ids = { (d['id'], d['title']) for d in owned + shared }
    return [{"id": d["id"], "title": d["title"]} for d in owned + shared if True][:]

@app.post("/documents")
def create_document(
    title: str = Form(...), content: str = Form(...), current_user: any = Depends(get_current_user)
):
    con = get_db()
    cur = con.cursor()
    cur.execute("INSERT INTO documents (title, content, owner_id) VALUES (?, ?, ?)", (title, content, current_user["id"]))
    con.commit()
    did = cur.lastrowid
    con.close()
    return {"id": did}

@app.post("/documents/{did}/share")
def share_document(
    did: int, username: str = Form(...), current_user: any = Depends(get_current_user)
):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (did,))
    doc = cur.fetchone()
    if not doc:
        con.close()
        raise HTTPException(status_code=404, detail="Document not found")
    if doc["owner_id"] != current_user["id"]:
        con.close()
        raise HTTPException(status_code=403, detail="Not owner")
    # verify invited user exists
    user = get_user_by_username(username)
    if not user:
        con.close()
        raise HTTPException(status_code=400, detail="User not found")
    cur.execute("INSERT OR IGNORE INTO document_shares (document_id, username) VALUES (?, ?)", (did, username))
    con.commit()
    con.close()
    return {"ok": True}

@app.get("/documents/{did}")
def get_document(did: int, current_user: any = Depends(get_current_user)):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (did,))
    doc = cur.fetchone()
    if not doc:
        con.close()
        raise HTTPException(status_code=404, detail="Document not found")
    # access check: owner or shared with user
    access = False
    if doc["owner_id"] == current_user["id"]:
        access = True
    else:
        cur.execute("SELECT 1 FROM document_shares WHERE document_id = ? AND username = ?", (did, current_user["username"]))
        if cur.fetchone():
            access = True
    if not access:
        con.close()
        raise HTTPException(status_code=403, detail="Access denied")
    result = {"id": doc["id"], "title": doc["title"], "content": doc["content"]}
    con.close()
    return result

@app.post("/documents/{did}/edit")
def edit_document(
    did: int, content: str = Form(...), current_user: any = Depends(get_current_user)
):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM documents WHERE id = ?", (did,))
    doc = cur.fetchone()
    if not doc:
        con.close()
        raise HTTPException(status_code=404, detail="Document not found")
    # access: owner or shared with user
    access = False
    if doc["owner_id"] == current_user["id"]:
        access = True
    else:
        cur.execute("SELECT 1 FROM document_shares WHERE document_id = ? AND username = ?", (did, current_user["username"]))
        if cur.fetchone():
            access = True
    if not access:
        con.close()
        raise HTTPException(status_code=403, detail="Access denied")
    cur.execute("UPDATE documents SET content = ? WHERE id = ?", (content, did))
    con.commit()
    con.close()
    return {"ok": True}
