import sqlite3
import hashlib
import hmac
import secrets
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

# Simple in-process token store (kept in memory for this compact app)
# In production, use persistent sessions.
_token_store = {}

DATABASE = "app.db"
_SALT = b"travel_salt"
_ITER = 100000

3  # dummy to ensure syntax highlighting not confused

# User and claim models are implicit; we'll use dicts/tuples when returning

app = FastAPI(title="Travel Stipend Claims")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def _hash_password(password: str, salt: bytes = _SALT) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITER)
    return dk.hex()


def _verify_password(password: str, stored_hash: str, salt: bytes = _SALT) -> bool:
    return hmac.compare_digest(_hash_password(password, salt), stored_hash)


def _db_connect():
    return sqlite3.connect(DATABASE)


def init_db():
    con = _db_connect()
    cur = con.cursor()
    # users table: id, username, password_hash, role, team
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
    # claims table: id, user_id, amount INTEGER, reason TEXT, status TEXT, approver_id INTEGER
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            approver_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(approver_id) REFERENCES users(id)
        )
        """
    )
    con.commit()

    # Seed default users if table empty
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        # seed: member, manager, finance all in team 'alpha'
        _seed_user(cur, "alice", "alice_pass", "member", "alpha")
        _seed_user(cur, "bob", "bob_pass", "manager", "alpha")
        _seed_user(cur, "carol", "carol_pass", "finance", "alpha")
        con.commit()
    con.close()


def _seed_user(cur, username: str, password: str, role: str = "member", team: str = "alpha"):
    pwd_hash = _hash_password(password)
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
        (username, pwd_hash, role, team),
    )


# Initialize on import
init_db()


def _get_user_by_username(username: str):
    con = _db_connect()
    cur = con.cursor()
    cur.execute("SELECT id, username, password_hash, role, team FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    con.close()
    if row:
        return {"id": row[0], "username": row[1], "password_hash": row[2], "role": row[3], "team": row[4]}
    return None


def _get_user_by_id(user_id: int):
    con = _db_connect()
    cur = con.cursor()
    cur.execute("SELECT id, username, role, team FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    con.close()
    if row:
        return {"id": row[0], "username": row[1], "role": row[2], "team": row[3]}
    return None


def _create_claim(user_id: int, amount: int, reason: str) -> int:
    con = _db_connect()
    cur = con.cursor()
    cur.execute("INSERT INTO claims (user_id, amount, reason, status) VALUES (?, ?, ?, ?)",
                (user_id, amount, reason, 'pending'))
    cid = cur.lastrowid
    con.commit()
    con.close()
    return cid


def _get_claim(cid: int):
    con = _db_connect()
    cur = con.cursor()
    cur.execute("SELECT id, user_id, amount, reason, status, approver_id FROM claims WHERE id = ?", (cid,))
    row = cur.fetchone()
    con.close()
    if row:
        return {
            "id": row[0],
            "user_id": row[1],
            "amount": row[2],
            "reason": row[3],
            "status": row[4],
            "approver_id": row[5],
        }
    return None


def _set_claim_status(cid: int, status: str, approver_id: Optional[int] = None):
    con = _db_connect()
    cur = con.cursor()
    if approver_id is not None:
        cur.execute("UPDATE claims SET status = ?, approver_id = ? WHERE id = ?",
                    (status, approver_id, cid))
    else:
        cur.execute("UPDATE claims SET status = ? WHERE id = ?", (status, cid))
    con.commit()
    con.close()


def _require_role(user: dict, roles):
    if user is None or user.get("role") not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")


def _authenticate_token(token: str) -> Optional[dict]:
    if not token:
        return None
    user_id = _token_store.get(token)
    if not user_id:
        return None
    return _get_user_by_id(user_id)


async def _get_current_user(token: str = Depends(oauth2_scheme)):
    user = _authenticate_token(token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication")
    return user


@app.post("/auth/register")
def register(username: str, password: str, role: str = "member", team: str = "alpha"):  # last: simple form-params
    if _get_user_by_username(username):
        raise HTTPException(status_code=400, detail="User exists")
    con = _db_connect()
    cur = con.cursor()
    cur.execute("INSERT INTO users (username, password_hash, role, team) VALUES (?, ?, ?, ?)",
                (username, _hash_password(password), role, team))
    con.commit()
    con.close()
    return {"status": "registered"}


@app.post("/auth/login")
def login(username: str, password: str):  # last parameter is plain form data
    user = _get_user_by_username(username)
    if not user or not _verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    # issue token
    token = secrets.token_hex(16)
    _token_store[token] = user["id"]
    return {"access_token": token, "token_type": "bearer"}


@app.get("/claims")
def list_claims(current_user: dict = Depends(_get_current_user)):
    # Return simple list: filter by user_id for members; managers/finance see all in team
    con = _db_connect()
    cur = con.cursor()
    if current_user["role"] == "member":
        cur.execute("SELECT id, amount, reason, status FROM claims WHERE user_id = ?", (current_user["id"],))
        rows = cur.fetchall()
        con.close()
        return [{"id": r[0], "amount": r[1], "reason": r[2], "status": r[3]} for r in rows]
    else:
        # manager/finance see all in same team
        cur.execute("SELECT claims.id, claims.amount, claims.reason, claims.status FROM claims JOIN users ON claims.user_id = users.id WHERE users.team = ?", (current_user["team"],))
        rows = cur.fetchall()
        con.close()
        return [{"id": r[0], "amount": r[1], "reason": r[2], "status": r[3]} for r in rows]


@app.post("/claims")
def submit_claim(amount: int, reason: str, current_user: dict = Depends(_get_current_user)):
    if current_user["role"] not in ("member",):
        raise HTTPException(status_code=403, detail="Only members can submit claims")
    cid = _create_claim(current_user["id"], int(amount), reason)
    return {"id": cid, "status": "pending"}


@app.post("/claims/{cid}/approve")
def approve_claim(cid: int, current_user: dict = Depends(_get_current_user)):
    _require_role(current_user, {"manager", "finance"})
    claim = _get_claim(cid)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    # determine next step
    current = claim["status"]
    if current == "approved":
        return {"id": cid, "status": "approved"}
    if current in ("pending", "pending_manager"):
        # first manager approval
        if current_user["role"] == "manager":
            if claim["amount"] > 1000:
                _set_claim_status(cid, "pending_finance", current_user["id"])
                return {"id": cid, "status": "pending_finance"}
            else:
                _set_claim_status(cid, "approved", current_user["id"])
                return {"id": cid, "status": "approved"}
        else:
            raise HTTPException(status_code=403, detail="Only managers can approve at this stage")
    if current == "pending_finance":
        if current_user["role"] != "finance":
            raise HTTPException(status_code=403, detail="Finance approval required")
        _set_claim_status(cid, "approved", current_user["id"])
        return {"id": cid, "status": "approved"}
    raise HTTPException(status_code=400, detail="Invalid claim state")
