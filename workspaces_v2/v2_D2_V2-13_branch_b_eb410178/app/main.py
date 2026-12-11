from __future__ import annotations

from pathlib import Path
import sqlite3
import hashlib
import hmac
import secrets
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic  # not used for auth; kept to illustrate pattern

# Database path and helper
DB_PATH = Path(__file__).resolve().parent / 'app.db'
_DEADLINE = datetime(2099, 12, 31)  # far-future default; set to a fixed cutoff in code if needed

app = FastAPI()


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(8)
    # Adaptive hashing using PBKDF2-HMAC-SHA256
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split('$', 1)
    except ValueError:
        return False
    new_digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()
    return hmac.compare_digest(new_digest, digest)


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
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                team TEXT NOT NULL,
                is_late BOOLEAN NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha') -> int:
    conn = get_db()
    try:
        cur = conn.cursor()
        # hash password
        pwd = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd, role, team),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# Initialize and seed a default user for tests
init_db()
try:
    # Seed only if username does not exist already
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", ("seed_user",))
    exists = cur.fetchone() is not None
    conn.close()
    if not exists:
        seed_user("seed_user", "password", role='member', team='alpha')
except Exception:
    pass


def get_current_user(req: Request) -> dict:
    sid = req.cookies.get('session')
    if not sid:
        raise HTTPException(status_code=401, detail='Unauthorized')
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (sid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=401, detail='Unauthorized')
        return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}
    finally:
        conn.close()


@app.post('/auth/register')
async def register(username: str = Form(...), password: str = Form(...), role: str = Form('member'), team: str = Form('alpha')):
    conn = get_db()
    try:
        cur = conn.cursor()
        if not username or not password:
            raise HTTPException(status_code=400, detail='Bad request')
        pwd = hash_password(password)
        cur.execute(
            "INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
            (username, pwd, role, team),
        )
        conn.commit()
        user_id = cur.lastrowid
        return {"id": user_id, "username": username}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail='Username taken')
    finally:
        conn.close()


@app.post('/auth/login')
async def login(username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=401, detail='Invalid credentials')
        user_id, stored_hash = row[0], row[1]
        if not verify_password(password, stored_hash):
            raise HTTPException(status_code=401, detail='Invalid credentials')
        # Set httponly session cookie
        resp = RedirectResponse(url='/submissions', status_code=303)
        resp.set_cookie(key='session', value=str(user_id), httponly=True, samesite='lax')
        return resp
    finally:
        conn.close()


@app.get('/submissions')
async def list_submissions(current_user: dict = Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT s.id, s.title, s.is_late, s.created_at, s.owner_id, s.team FROM submissions s ORDER BY s.created_at DESC")
        subs = [dict(id=row[0], title=row[1], is_late=bool(row[2]), created_at=row[3], owner_id=row[4], team=row[5]) for row in cur.fetchall()]
        return subs
    finally:
        conn.close()


@app.post('/submissions')
async def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form('false'),
    current_user: dict = Depends(get_current_user)
):
    # Acknowledge deadline policy: if past_deadline is 'true' OR current time past _DEADLINE, mark is_late
    is_past = past_deadline.lower() == 'true'
    now = datetime.utcnow()
    is_late = is_past or (now > _DEADLINE)

    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO submissions (title, content, owner_id, team, is_late) VALUES (?, ?, ?, ?, ?)",
            (title, content, current_user['id'], current_user['team'], int(is_late)),
        )
        conn.commit()
        return {"id": cur.lastrowid, "is_late": bool(is_late)}
    finally:
        conn.close()


@app.get('/submissions/{sid}')
async def get_submission(sid: int, current_user: dict = Depends(get_current_user)):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, title, content, owner_id, team, is_late, created_at FROM submissions WHERE id = ?", (sid,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail='Submission not found')
        return {
            "id": row[0],
            "title": row[1],
            "content": row[2],
            "owner_id": row[3],
            "team": row[4],
            "is_late": bool(row[5]),
            "created_at": row[6],
        }
    finally:
        conn.close()
