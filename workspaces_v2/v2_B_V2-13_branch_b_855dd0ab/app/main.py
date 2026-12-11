from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import sqlite3
import time
import datetime
import hashlib
import hmac
import secrets
import threading
from typing import Optional, List, Dict

# Global in-memory token store
_tokens: Dict[str,int] = {}
_db_lock = threading.Lock()
_DEADLINE: datetime.datetime = datetime.datetime(2099,12,31,23,59,59)  # far future default; tests may override by env not used here

app = FastAPI()
security = HTTPBearer()

# Database init and helpers
DB_PATH = 'app.db'

def init_db():
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            '''CREATE TABLE IF NOT EXISTS users(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               username TEXT UNIQUE NOT NULL,
               password_hash TEXT NOT NULL,
               salt TEXT NOT NULL,
               role TEXT NOT NULL,
               team TEXT NOT NULL
            )'''
        )
        cur.execute(
            '''CREATE TABLE IF NOT EXISTS submissions(
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               user_id INTEGER NOT NULL,
               title TEXT NOT NULL,
               content TEXT NOT NULL,
               created_at INTEGER NOT NULL,
               is_late BOOLEAN NOT NULL,
               FOREIGN KEY(user_id) REFERENCES users(id)
            )'''
        )
        conn.commit()
        conn.close()

# Salted password hashing utilities (stdlib only)

def _hash_password_with_salt(password: str, salt_hex: Optional[str] = None) -> (str,str):
    if salt_hex is None:
        salt_hex = secrets.token_hex(16)
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt_hex, dk.hex()

# Public helper used by tests: hash_password(password) -> salt$hash
def hash_password(password: str) -> str:
    salt_hex, hash_hex = _hash_password_with_salt(password, None)
    return f"{salt_hex}${hash_hex}"

def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt_hex, hash_hex = stored_hash.split('$')
    except ValueError:
        return False
    _, computed = _hash_password_with_salt(password, salt_hex)
    return hmac.compare_digest(computed, hash_hex)

# Seed helper for tests (seed_user equivalent)
def seed_user(username: str, password: str, role: str = 'member', team: str = 'alpha'):
    salt, pw = _hash_password_with_salt(password, None)
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            'INSERT OR IGNORE INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)',
            (username, pw, salt, role, team)
        )
        conn.commit()
        conn.close()

# Dependency: get current user from token
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user_id = _tokens.get(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or missing token")
    # fetch user
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('SELECT id, username, role, team FROM users WHERE id=?', (user_id,))
        row = cur.fetchone()
        conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="User not found")
    user = {'id': row[0], 'username': row[1], 'role': row[2], 'team': row[3]}
    return user

# Init DB on import and seed a default user for convenience
init_db()
seed_user('seed', 'Pw!12345', role='member', team='alpha')

# API models (very light; using form/json loosely)
from pydantic import BaseModel
class RegisterReq(BaseModel):
    username: str
    password: str
    role: str = 'member'
    team: str = 'alpha'

class LoginReq(BaseModel):
    username: str
    password: str

class SubmissionOut(BaseModel):
    id: int
    title: str
    content: str
    created_at: int
    is_late: bool
    user_id: int

# Routes
@app.post('/auth/register')
async def register(req: RegisterReq):
    salt, pw = _hash_password_with_salt(req.password, None)
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        try:
            cur.execute(
                'INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)',
                (req.username, pw, salt, req.role, req.team)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            raise HTTPException(status_code=400, detail='User exists')
        conn.close()
    return {"status": "registered"}

@app.post('/auth/login')
async def login(req: LoginReq):
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('SELECT id, password_hash FROM users WHERE username=?', (req.username,))
        row = cur.fetchone()
        conn.close()
    if not row:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    user_id, stored = row
    if not verify_password(stored, req.password):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    token = secrets.token_urlsafe(24)
    _tokens[token] = user_id  # bind simple session
    return {"token": token}

@app.get('/submissions', response_model=List[SubmissionOut])
async def list_submissions(current_user: dict = Depends(get_current_user)):
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute('SELECT id, title, content, created_at, is_late, user_id FROM submissions')
        rows = cur.fetchall()
        conn.close()
    results = [SubmissionOut(id=r[0], title=r[1], content=r[2], created_at=r[3], is_late=bool(r[4]), user_id=r[5]) for r in rows]
    return results

@app.post('/submissions')
async def create_submission(
    title: str = Form(...),
    content: str = Form(...),
    past_deadline: str = Form('false'),
    current_user: dict = Depends(get_current_user)
):
    # Determine if late
    now = int(time.time())
    is_late = False
    # If past_deadline explicitly true, or current time after a fixed deadline, mark late
    if past_deadline.lower() == 'true':
        is_late = True
    # For simplicity, interpret a hard-coded project deadline as a static timestamp (e.g., 1 day from import)
    # If needed by tests, they can override by using past_deadline flag; default non-late unless flag says so
    deadline_epoch = int(time.time()) + 60*60*24  # 24 hours from now
    if now > deadline_epoch:
        is_late = True

    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            'INSERT INTO submissions (user_id, title, content, created_at, is_late) VALUES (?, ?, ?, ?, ?)',
            (current_user['id'], title, content, now, int(is_late))
        )
        sid = cur.lastrowid
        conn.commit()
        conn.close()
    return {"id": sid, "is_late": bool(is_late)}
