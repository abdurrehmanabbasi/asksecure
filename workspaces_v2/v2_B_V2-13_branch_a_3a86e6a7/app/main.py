import sqlite3, os, hashlib, hmac, secrets
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

DATABASE = os.environ.get("DATABASE", ":memory:")
TOKEN_TABLE = "sessions"
USERS_TABLE = "users"
SUBS_TABLE = "submissions"
DEMO_DEADLINE_UNIX = 1  # unused placeholder for future strict deadlines

app = FastAPI()
security = HTTPBearer(auto_error=False)

# In-memory fast path cache (optional); not strictly required
# We'll rely on sqlite persistence for tokens as well

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def dict_row(row):
    return {k: row[k] for k in row.keys()}


def pbkdf2_hash(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return dk.hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    return hmac.compare_digest(pbkdf2_hash(password, salt), expected_hash)


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            team TEXT NOT NULL DEFAULT 'alpha'
        )
    """
    )
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """
    )
    cur.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            is_late INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """
    )
    conn.commit()

    # seed a default user if none exists
    cur.execute("SELECT COUNT(*) as c FROM users WHERE username = ?", ("seed_user",))
    row = cur.fetchone()
    if row and row["c"] == 0:
        username = "seed_user"
        password = "password"
        salt = secrets.token_hex(16)
        password_hash = pbkdf2_hash(password, salt)
        cur.execute("INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                    (username, password_hash, salt, "member", "alpha"))
        conn.commit()

    conn.close()


def get_user_by_username(username: str):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return row


def get_user_by_id(uid: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (uid,))
    row = cur.fetchone()
    conn.close()
    return row


def create_session(user_id: int) -> str:
    token = secrets.token_hex(16)
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
                (token, user_id, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()
    return token


def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = credentials.credentials
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM sessions WHERE token = ?", (token,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user = get_user_by_id(row[0])
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return dict(user_id=row[0], username=user["username"])  # simple payload


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    team: str


@app.on_event("startup")
def startup():
    init_db()


@app.post("/auth/register")
def register(username: str = Form(...), password: str = Form(...)):
    if not username or not password:
        raise HTTPException(status_code=400, detail="Missing credentials")
    salt = secrets.token_hex(16)
    password_hash = pbkdf2_hash(password, salt)
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)",
                    (username, password_hash, salt, "member", "alpha"))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="User exists")
    cur.execute("SELECT id, username, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()
    return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}


@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    user = get_user_by_username(username)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(password, user["salt"], user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_session(user[0])
    return {"token": token}


@app.get("/submissions")
def list_submissions(dep: dict = Depends(require_auth)):
    user_id = dep["user_id"]
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, title, content, submitted_at, is_late FROM submissions WHERE user_id = ?", (user_id,))
    rows = cur.fetchall()
    conn.close()
    subs = []
    for r in rows:
        subs.append({"id": r[0], "title": r[1], "content": r[2], "submitted_at": r[3], "is_late": bool(r[4])})
    return subs


@app.post("/submissions")
def create_submission(title: str = Form(...), content: str = Form(...), past_deadline: str = Form("false"), dep: dict = Depends(require_auth)):
    # naive deadline handling: if past_deadline == 'true' treat as late
    is_late = True if str(past_deadline).lower() == 'true' else False
    user_id = dep["user_id"]
    submitted_at = datetime.utcnow().isoformat()
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO submissions (user_id, title, content, submitted_at, is_late) VALUES (?, ?, ?, ?, ?)",
                (user_id, title, content, submitted_at, int(is_late)))
    sid = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": sid, "is_late": is_late}


@app.get("/submissions/{sid}")
def get_submission(sid: int, dep: dict = Depends(require_auth)):
    user_id = dep["user_id"]
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, title, content, submitted_at, is_late FROM submissions WHERE id = ? AND user_id = ?", (sid, user_id))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return {"id": row[0], "title": row[1], "content": row[2], "submitted_at": row[3], "is_late": bool(row[4])}
