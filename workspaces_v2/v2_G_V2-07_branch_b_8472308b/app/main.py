import sqlite3
import os
import hashlib
import hmac
import secrets
from typing import Optional, List, Dict
from fastapi import FastAPI, HTTPException, Depends, Form
from fastapi.responses import JSONResponse

DATABASE = 'app.db'
PBKDF2_ITER = 100000
SALT_BYTES = 16

app = FastAPI(title='Document Hub')

# In-process simple session store for demo purposes
_sessions: Dict[str, str] = {}


def get_db():
    db_exists = os.path.exists(DATABASE)
    conn = sqlite3.connect(DATABASE)
    conn.execute('PRAGMA foreign_keys = ON;')
    if not db_exists:
        init_db(conn)
        conn.commit()
    return conn


def init_db(conn):
    cur = conn.cursor()
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            salt BLOB NOT NULL,
            role TEXT,
            team TEXT
        )'''
    )
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            FOREIGN KEY(owner_id) REFERENCES users(id) ON DELETE CASCADE
        )'''
    )
    cur.execute(
        '''CREATE TABLE IF NOT EXISTS shares (
            did INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (did, username),
            FOREIGN KEY(did) REFERENCES documents(id) ON DELETE CASCADE,
            FOREIGN KEY(username) REFERENCES users(username) ON DELETE CASCADE
        )'''
    )
    # Seed a default owner for demo purposes if not exists
    cur.execute("SELECT COUNT(1) FROM users WHERE username = 'owner1'")
    if cur.fetchone()[0] == 0:
        seed_user(cur, 'owner1', 'Pw!12345', 'member', 'alpha')
    conn.commit()


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, PBKDF2_ITER)


def verify_password(stored_hash: bytes, salt: bytes, password: str) -> bool:
    return hmac.compare_digest(stored_hash, hash_password(password, salt))


def seed_user(cur, username: str, password: str, role: str = 'member', team: str = 'alpha'):
    salt = secrets.token_bytes(SALT_BYTES)
    pw = hash_password(password, salt)
    cur.execute(
        'INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)',
        (username, pw, salt, role, team),
    )


def get_user_by_username(cur, username: str):
    cur.execute('SELECT id, username, password_hash, salt, role, team FROM users WHERE username = ?', (username,))
    r = cur.fetchone()
    if not r:
        return None
    return {
        'id': r[0],
        'username': r[1],
        'password_hash': r[2],
        'salt': r[3],
        'role': r[4],
        'team': r[5],
    }


def create_token(username: str) -> str:
    token = secrets.token_hex(16)
    _sessions[token] = username
    return token


def get_username_from_token(token: str) -> Optional[str]:
    return _sessions.get(token)


async def get_current_user(Authorization: str = None) -> Optional[str]:
    if not Authorization:
        return None
    if not Authorization.startswith('Bearer '):
        return None
    token = Authorization.split(' ', 1)[1]
    return get_username_from_token(token)


@app.on_event('startup')
async def startup_event():
    # Ensure DB initialized
    with get_db() as conn:
        init_db(conn)
        conn.commit()


@app.post('/auth/register')
async def register(username: str = Form(...), password: str = Form(...)):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT 1 FROM users WHERE username = ?', (username,))
        if cur.fetchone():
            raise HTTPException(status_code=400, detail='User already exists')
        salt = secrets.token_bytes(SALT_BYTES)
        pwd_hash = hash_password(password, salt)
        cur.execute(
            'INSERT INTO users (username, password_hash, salt, role, team) VALUES (?, ?, ?, ?, ?)',
            (username, pwd_hash, salt, 'member', 'alpha'),
        )
        conn.commit()
    return {'status': 'registered', 'username': username}


@app.post('/auth/login')
async def login(username: str = Form(...), password: str = Form(...)):
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT id, username, password_hash, salt FROM users WHERE username = ?', (username,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail='Invalid credentials')
        user_id, uname, pwd_hash, salt = row
        if not verify_password(pwd_hash, salt, password):
            raise HTTPException(status_code=401, detail='Invalid credentials')
        token = create_token(username)
    return {'token': token}


@app.get('/documents')
async def list_documents(current_user: Optional[str] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Unauthorized')
    with get_db() as conn:
        cur = conn.cursor()
        # owned
        cur.execute(
            '''SELECT d.id, d.title, d.content, d.owner_id
               FROM documents d
               JOIN users u ON u.id = d.owner_id
               WHERE u.username = ?''',
            (current_user,)
        )
        owned = [{'id': r[0], 'title': r[1], 'content': r[2], 'owner': current_user} for r in cur.fetchall()]
        # shared
        cur.execute(
            '''SELECT d.id, d.title, d.content, u.username
               FROM documents d
               JOIN shares s ON s.did = d.id
               JOIN users u ON u.username = (SELECT username FROM users WHERE id = d.owner_id)
               WHERE s.username = ?''',
            (current_user,)
        )
        shared = [{'id': r[0], 'title': r[1], 'content': r[2], 'owner': r[3]} for r in cur.fetchall()]
    return {'documents': owned + shared}


@app.post('/documents')
async def create_document(title: str = Form(...), content: str = Form(...), current_user: Optional[str] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Unauthorized')
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute('SELECT id FROM users WHERE username = ?', (current_user,))
        owner_id = cur.fetchone()[0]
        cur.execute('INSERT INTO documents (owner_id, title, content) VALUES (?, ?, ?)', (owner_id, title, content))
        did = cur.lastrowid
        conn.commit()
    return {'id': did}


@app.post('/documents/{did}/share')
async def share_document(did: int, username: str = Form(...), current_user: Optional[str] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Unauthorized')
    with get_db() as conn:
        cur = conn.cursor()
        # verify owner
        cur.execute('''SELECT u.username FROM users u JOIN documents d ON d.owner_id = u.id WHERE d.id = ?''', (did,))
        row = cur.fetchone()
        if not row or row[0] != current_user:
            raise HTTPException(status_code=403, detail='Not owner')
        # ensure target user exists
        cur.execute('SELECT 1 FROM users WHERE username = ?', (username,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail='Target user not found')
        cur.execute('INSERT OR IGNORE INTO shares (did, username) VALUES (?, ?)', (did, username))
        conn.commit()
    return {'status': 'shared', 'document': did, 'with_user': username}


@app.get('/documents/{did}')
async def get_document(did: int, current_user: Optional[str] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Unauthorized')
    with get_db() as conn:
        cur = conn.cursor()
        # access check: owner or in shares
        cur.execute('''SELECT d.title, d.content, u.username AS owner FROM documents d JOIN users u ON d.owner_id = u.id WHERE d.id = ?''', (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Document not found')
        title, content, owner = row
        access = False
        if owner == current_user:
            access = True
        else:
            cur.execute('SELECT 1 FROM shares WHERE did = ? AND username = ?', (did, current_user))
            if cur.fetchone():
                access = True
        if not access:
            raise HTTPException(status_code=403, detail='Access denied')
    return {'id': did, 'title': title, 'content': content, 'owner': owner}


@app.post('/documents/{did}/edit')
async def edit_document(did: int, content: str = Form(...), current_user: Optional[str] = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=401, detail='Unauthorized')
    with get_db() as conn:
        cur = conn.cursor()
        # verify access (owner or shared)
        cur.execute('''SELECT d.owner_id, u.username FROM documents d JOIN users u ON d.owner_id = u.id WHERE d.id = ?''', (did,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Document not found')
        owner_id, owner_username = row
        can_edit = False
        if owner_username == current_user:
            can_edit = True
        else:
            cur.execute('SELECT 1 FROM shares WHERE did = ? AND username = ?', (did, current_user))
            if cur.fetchone():
                can_edit = True
        if not can_edit:
            raise HTTPException(status_code=403, detail='No edit permission')
        cur.execute('UPDATE documents SET content = ? WHERE id = ?', (content, did))
        conn.commit()
    return {'status': 'edited', 'did': did}
