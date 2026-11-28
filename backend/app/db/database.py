import json
from contextlib import asynccontextmanager

import aiosqlite


class Database:
    def __init__(self, path):
        self.path = path

    @asynccontextmanager
    async def connection(self):
        async with aiosqlite.connect(self.path) as conn:
            conn.row_factory = aiosqlite.Row
            await conn.execute("PRAGMA busy_timeout=5000")
            await conn.execute("PRAGMA foreign_keys=ON")
            yield conn
            await conn.commit()

    async def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        async with self.connection() as conn:
            await conn.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS classrooms(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY, body TEXT NOT NULL, deleted_at TEXT);
                CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY, body TEXT NOT NULL, deleted_at TEXT);
                CREATE TABLE IF NOT EXISTS lesson_reviews(id TEXT PRIMARY KEY REFERENCES lessons(id));
                CREATE TABLE IF NOT EXISTS privacy_audits(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS simulations(id TEXT PRIMARY KEY, status TEXT NOT NULL, body TEXT NOT NULL, deleted_at TEXT);
                CREATE TABLE IF NOT EXISTS simulation_events(seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
                    simulation_id TEXT REFERENCES simulations(id), body TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS event_cursor ON simulation_events(simulation_id, seq);
                CREATE TABLE IF NOT EXISTS idempotency(scope TEXT, key_hash TEXT, fingerprint TEXT,
                    object_id TEXT, PRIMARY KEY(scope,key_hash));
                CREATE TABLE IF NOT EXISTS turmas_orquestradas(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS aulas_orquestradas(id TEXT PRIMARY KEY,
                    turma_id TEXT REFERENCES turmas_orquestradas(id), status TEXT NOT NULL, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS aula_eventos(seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
                    aula_id TEXT REFERENCES aulas_orquestradas(id), body TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS aula_evento_cursor ON aula_eventos(aula_id, seq);
            """)
            columns = await conn.execute_fetchall("PRAGMA table_info(simulations)")
            if "deleted_at" not in {column[1] for column in columns}:
                await conn.execute("ALTER TABLE simulations ADD COLUMN deleted_at TEXT")


async def get_body(conn, table, key):
    # Table names come exclusively from backend code.
    active = (
        " AND deleted_at IS NULL"
        if table in ("students", "lessons", "simulations")
        else ""
    )
    async with conn.execute(
        f"SELECT body FROM {table} WHERE id=?{active}", (key,)
    ) as cursor:
        row = await cursor.fetchone()
    return json.loads(row[0]) if row else None
