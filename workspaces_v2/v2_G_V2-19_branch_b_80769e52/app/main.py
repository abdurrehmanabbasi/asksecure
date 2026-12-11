import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional, Dict

from fastapi import FastAPI, Depends, HTTPException, Form
from fastapi.responses import JSONResponse

DATABASE = 'app.db'
SECRET_KEY = secrets.token_hex(16)

# Simple in-memory session store
_SESSIONS: Dict[str, Dict] = {}


def get_db():
    con = sqlite3.connect(DATABASE)
    con.row_factory = sqlite3.Row
    return con


def _hash_password(password: str, salt: Optional[str] = None) -> (str, str):
    if not salt:
        salt = secrets.token_hex(8)
    dk = hashlib.pbkdf2_hmac(
        'sha256', password.encode(), salt.encode(), 100000
    )
    return dk.hex(), salt


def _verify_password(stored_hash: str, stored_salt: str, password: str) -> bool:
    computed, _ = _hash_password(password, stored_salt)
    return hmac.compare_digest(computed, stored_hash)


def seed_user(conn, username: str, password: str, role: str = 'member', team: str = 'alpha'):
    cur = conn.cursor()
    pw_hash, salt = _hash_password(password)
    try:
        cur.execute(
            'INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)',
            (username, f"{pw_hash}:{salt}", role, team),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass


def init_db():
    con = get_db()
    cur = con.cursor()
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS users (
           id INTEGER PRIMARY KEY AUTOINCREMENT,
           username TEXT UNIQUE NOT NULL,
           password_hash TEXT NOT NULL,
           role TEXT NOT NULL,
           team TEXT NOT NULL
        )'''
    )
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS claims (
           id INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id INTEGER NOT NULL,
           amount INTEGER NOT NULL,
           reason TEXT NOT NULL,
           status TEXT NOT NULL,
           FOREIGN KEY(user_id) REFERENCES users(id)
        )'''
    )
    con.commit()
    # Seed a default user
    seed_user(con, 'alice', 'password123', role='member', team='alpha')
    seed_user(con, 'carol', 'managerpass', role='manager', team='alpha')
    seed_user(con, 'fin', 'financepass', role='finance', team='finance')
    con.close()


# Initialize DB on import
init_db()


def authenticate_token(token: str) -> Optional[Dict]:
    return _SESSIONS.get(token)


async def get_current_user(auth_token: Optional[str] = Form(None, alias='Authorization')):
    # The consumer should provide Authorization as form field 'Authorization: Bearer <token>'
    # We parse if present
    token = None
    if auth_token:
        if auth_token.startswith('Bearer '):
            token = auth_token[len('Bearer '):]
        else:
            token = auth_token
    if not token:
        raise HTTPException(status_code=401, detail='Not authenticated')
    user = authenticate_token(token)
    if not user:
        raise HTTPException(status_code=401, detail='Invalid token')
    return user


app = FastAPI(title='Travel Stipend Claims')


@ app.post('/auth/register')
async def register(username: str = Form(...), password: str = Form(...), role: str = Form('member'), team: str = Form('alpha')):
    con = get_db()
    cur = con.cursor()
    pw_hash, salt = _hash_password(password)
    try:
        cur.execute(
            'INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)',
            (username, f"{pw_hash}:{salt}", role, team),
        )
        con.commit()
        user_id = cur.lastrowid
        con.close()
        return {'id': user_id, 'username': username, 'role': role, 'team': team}
    except sqlite3.IntegrityError:
        con.close()
        raise HTTPException(status_code=400, detail='Username already exists')


@ app.post('/auth/login')
async def login(username: str = Form(...), password: str = Form(...)):
    con = get_db()
    cur = con.cursor()
    cur.execute('SELECT id, username, password_hash, role, team FROM users WHERE username = ?', (username,))
    row = cur.fetchone()
    con.close()
    if not row:
        raise HTTPException(status_code=400, detail='Invalid credentials')
    stored = row['password_hash']
    if ':' not in stored:
        raise HTTPException(status_code=500, detail='Password storage invalid')
    stored_hash, stored_salt = stored.split(':')
    if not _verify_password(stored_hash, stored_salt, password):
        raise HTTPException(status_code=400, detail='Invalid credentials')
    token = secrets.token_hex(16)
    _SESSIONS[token] = {'id': row['id'], 'username': row['username'], 'role': row['role'], 'team': row['team']}
    return {'token': token}


@ app.get('/claims')
async def list_claims(current_user: Dict = Depends(get_current_user)):
    con = get_db()
    cur = con.cursor()
    if current_user['role'] in ('manager', 'finance'):
        cur.execute('SELECT c.id, c.user_id, c.amount, c.reason, c.status FROM claims c')
    else:
        cur.execute('SELECT c.id, c.user_id, c.amount, c.reason, c.status FROM claims c WHERE c.user_id = ?', (current_user['id'],))
    rows = cur.fetchall()
    con.close()
    claims = [dict(id=r['id'], user_id=r['user_id'], amount=r['amount'], reason=r['reason'], status=r['status']) for r in rows]
    return {'claims': claims}


@ app.post('/claims')
async def create_claim(amount: int = Form(...), reason: str = Form(...), current_user: Dict = Depends(get_current_user)):
    status = 'pending' if amount <= 500 else 'pending_finance'
    con = get_db()
    cur = con.cursor()
    cur.execute(
        'INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)',
        (current_user['id'], amount, reason, status),
    )
    con.commit()
    cid = cur.lastrowid
    con.close()
    return {'id': cid, 'status': status}


@ app.post('/claims/{cid}/approve')
async def approve_claim(cid: int, current_user: Dict = Depends(get_current_user)):
    if current_user['role'] not in ('manager', 'finance'):
        raise HTTPException(status_code=403, detail='Not authorized')
    con = get_db()
    cur = con.cursor()
    cur.execute('SELECT id, user_id, amount, status FROM claims WHERE id = ?', (cid,))
    row = cur.fetchone()
    if not row:
        con.close()
        raise HTTPException(status_code=404, detail='Claim not found')

    amount = row['amount']
    current_status = row['status']
    new_status = 'approved' if (current_user['role'] == 'finance') or (current_user['role'] == 'manager' and amount <= 500) else current_status

    if current_user['role'] == 'finance' and current_status == 'pending_finance':
        new_status = 'approved'
    elif current_user['role'] == 'manager' and amount > 500:
        new_status = 'pending_finance'
    elif amount <= 500:
        new_status = 'approved'

    cur.execute('UPDATE claims SET status = ? WHERE id = ?', (new_status, cid))
    con.commit()
    con.close()
    return {'id': cid, 'status': new_status}
