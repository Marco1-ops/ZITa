import asyncio
import sqlite3
import time
from datetime import date

from config import DB_PATH, DEFAULT_DAILY_LIMIT, OWNER_ID

_lock = asyncio.Lock()


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH, timeout=20)
    c.row_factory = sqlite3.Row
    return c


def init():
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                joined_at INTEGER,
                banned INTEGER DEFAULT 0,
                is_admin INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS usage(
                user_id INTEGER, feature TEXT, day TEXT, count INTEGER,
                PRIMARY KEY(user_id, feature, day)
            );
            CREATE TABLE IF NOT EXISTS logs(ts INTEGER, text TEXT);
            """
        )
        c.execute(
            "INSERT OR IGNORE INTO users(id, first_name, joined_at, is_admin) VALUES(?,?,?,1)",
            (OWNER_ID, "OWNER", int(time.time())),
        )
        c.execute("UPDATE users SET is_admin=1 WHERE id=?", (OWNER_ID,))
        for k, v in (
            ("daily_limit", str(DEFAULT_DAILY_LIMIT)),
            ("maintenance", "0"),
            ("feat_ig", "1"), ("feat_tt", "1"), ("feat_ph", "1"),
            ("feat_tg", "1"), ("feat_vr", "1"),
        ):
            c.execute("INSERT OR IGNORE INTO settings(key, value) VALUES(?,?)", (k, v))


async def _run(fn):
    async with _lock:
        return await asyncio.to_thread(fn)


# ---------- users ----------
def _upsert(uid, username, first_name):
    with _conn() as c:
        c.execute(
            """INSERT INTO users(id, username, first_name, joined_at) VALUES(?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name""",
            (uid, username, first_name, int(time.time())),
        )


async def upsert_user(uid, username, first_name):
    await _run(lambda: _upsert(uid, username, first_name))


async def get_user(uid):
    def f():
        with _conn() as c:
            r = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            return dict(r) if r else None
    return await _run(f)


async def is_admin(uid) -> bool:
    if uid == OWNER_ID:
        return True
    u = await get_user(uid)
    return bool(u and u["is_admin"])


async def set_admin(uid, val):
    def f():
        with _conn() as c:
            c.execute("UPDATE users SET is_admin=? WHERE id=?", (1 if val else 0, uid))
            if val:
                c.execute("INSERT OR IGNORE INTO users(id, first_name, joined_at, is_admin) VALUES(?,?,?,1)",
                          (uid, "ADMIN", int(time.time())))
    await _run(f)


async def set_banned(uid, val):
    def f():
        with _conn() as c:
            c.execute("UPDATE users SET banned=? WHERE id=?", (1 if val else 0, uid))
            if val is False:
                c.execute("INSERT OR IGNORE INTO users(id, first_name, joined_at) VALUES(?,?,?)",
                          (uid, "USER", int(time.time())))
    await _run(f)


async def all_users():
    def f():
        with _conn() as c:
            return [dict(r) for r in c.execute("SELECT id FROM users").fetchall()]
    return await _run(f)


async def admins():
    def f():
        with _conn() as c:
            return [dict(r) for r in c.execute("SELECT id, first_name, username FROM users WHERE is_admin=1").fetchall()]
    return await _run(f)


async def recent_users(limit=15):
    def f():
        with _conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT id, username, first_name, banned FROM users ORDER BY joined_at DESC LIMIT ?", (limit,)
            ).fetchall()]
    return await _run(f)


async def find_user(term):
    def f():
        with _conn() as c:
            if term.isdigit():
                r = c.execute("SELECT id, username, first_name, banned FROM users WHERE id=?", (int(term),)).fetchone()
            else:
                r = c.execute("SELECT id, username, first_name, banned FROM users WHERE username LIKE ?",
                              (f"%{term}%",)).fetchone()
            return dict(r) if r else None
    return await _run(f)


async def count_users():
    def f():
        with _conn() as c:
            return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return await _run(f)


# ---------- settings ----------
async def get_setting(key, default=None):
    def f():
        with _conn() as c:
            r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return r["value"] if r else default
    return await _run(f)


async def set_setting(key, value):
    def f():
        with _conn() as c:
            c.execute("INSERT INTO settings(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                      (key, str(value)))
    await _run(f)


# ---------- usage ----------
def _today():
    return date.today().isoformat()


async def used(uid, feature) -> int:
    def f():
        with _conn() as c:
            r = c.execute("SELECT count FROM usage WHERE user_id=? AND feature=? AND day=?",
                          (uid, feature, _today())).fetchone()
            return r["count"] if r else 0
    return await _run(f)


async def inc_usage(uid, feature):
    def f():
        with _conn() as c:
            c.execute(
                """INSERT INTO usage(user_id, feature, day, count) VALUES(?,?,?,1)
                   ON CONFLICT(user_id, feature, day) DO UPDATE SET count=count+1""",
                (uid, feature, _today()),
            )
    await _run(f)


async def total_usage_today():
    def f():
        with _conn() as c:
            return c.execute("SELECT COALESCE(SUM(count),0) FROM usage WHERE day=?", (_today(),)).fetchone()[0]
    return await _run(f)


async def top_features():
    def f():
        with _conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT feature, SUM(count) n FROM usage WHERE day=? GROUP BY feature ORDER BY n DESC LIMIT 5",
                (_today(),)).fetchall()]
    return await _run(f)


# ---------- logs ----------
async def log(text):
    def f():
        with _conn() as c:
            c.execute("INSERT INTO logs(ts, text) VALUES(?,?)", (int(time.time()), text))
            c.execute("DELETE FROM logs WHERE ts < ?", (int(time.time()) - 7 * 86400,))
    await _run(f)


async def recent_logs(limit=25):
    def f():
        with _conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT ts, text FROM logs ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()]
    return await _run(f)
