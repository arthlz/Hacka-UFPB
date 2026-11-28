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
                CREATE TABLE IF NOT EXISTS practice_links(
                    id TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL,
                    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    track TEXT NOT NULL, support TEXT NOT NULL, expires INTEGER NOT NULL,
                    classroom_id TEXT, simulation_id TEXT,
                    hints_used INTEGER NOT NULL DEFAULT 0);
                CREATE INDEX IF NOT EXISTS practice_expiry ON practice_links(expires);
                CREATE TABLE IF NOT EXISTS student_gamification(
                    student_id TEXT PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
                    body TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS erase_student_gamification
                    AFTER UPDATE OF deleted_at ON students
                    WHEN NEW.deleted_at IS NOT NULL
                    BEGIN DELETE FROM student_gamification WHERE student_id=NEW.id; END;
                CREATE TABLE IF NOT EXISTS practice_attempts(
                    link_id TEXT NOT NULL REFERENCES practice_links(id) ON DELETE CASCADE,
                    item INTEGER NOT NULL, choice INTEGER NOT NULL, correct INTEGER NOT NULL,
                    PRIMARY KEY(link_id,item,choice));
                CREATE TRIGGER IF NOT EXISTS erase_student_practice AFTER UPDATE OF deleted_at ON students
                    WHEN NEW.deleted_at IS NOT NULL
                    BEGIN DELETE FROM practice_links WHERE student_id=NEW.id; END;
                CREATE TABLE IF NOT EXISTS lessons(id TEXT PRIMARY KEY, body TEXT NOT NULL, deleted_at TEXT);
                CREATE TABLE IF NOT EXISTS lesson_reviews(id TEXT PRIMARY KEY REFERENCES lessons(id));
                CREATE TABLE IF NOT EXISTS privacy_audits(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS simulations(id TEXT PRIMARY KEY, status TEXT NOT NULL, body TEXT NOT NULL, deleted_at TEXT);
                CREATE TABLE IF NOT EXISTS simulation_events(seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL,
                    simulation_id TEXT REFERENCES simulations(id), body TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS event_cursor ON simulation_events(simulation_id, seq);
                CREATE TABLE IF NOT EXISTS idempotency(scope TEXT, key_hash TEXT, fingerprint TEXT,
                    object_id TEXT, PRIMARY KEY(scope,key_hash));
                CREATE TABLE IF NOT EXISTS classroom_layouts(classroom_id TEXT PRIMARY KEY REFERENCES classrooms(id),
                    body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS activities(id TEXT PRIMARY KEY,
                    simulation_id TEXT NOT NULL REFERENCES simulations(id),
                    page_index INTEGER, position INTEGER NOT NULL, body TEXT NOT NULL, deleted_at TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS activity_order
                    ON activities(simulation_id, coalesce(page_index,0), position);
                CREATE TABLE IF NOT EXISTS sheets(id TEXT PRIMARY KEY,
                    simulation_id TEXT NOT NULL REFERENCES simulations(id),
                    activity_id TEXT NOT NULL REFERENCES activities(id),
                    base_sheet_id TEXT REFERENCES sheets(id),
                    kind TEXT NOT NULL CHECK(kind IN ('BASE','ADAPTED')),
                    status TEXT NOT NULL CHECK(status IN ('DRAFT','APPROVED')),
                    body TEXT NOT NULL, deleted_at TEXT);
                CREATE INDEX IF NOT EXISTS sheet_by_activity ON sheets(activity_id);
                CREATE INDEX IF NOT EXISTS sheet_by_simulation ON sheets(simulation_id, status);
                CREATE TRIGGER IF NOT EXISTS approved_sheet_frozen BEFORE UPDATE OF body, status, kind ON sheets
                    WHEN OLD.status='APPROVED'
                    BEGIN SELECT RAISE(ABORT, 'approved sheet is immutable'); END;
                CREATE TABLE IF NOT EXISTS post_lesson_records(id TEXT PRIMARY KEY,
                    simulation_id TEXT NOT NULL REFERENCES simulations(id),
                    body TEXT NOT NULL, deleted_at TEXT);
                CREATE UNIQUE INDEX IF NOT EXISTS post_lesson_by_simulation
                    ON post_lesson_records(simulation_id) WHERE deleted_at IS NULL;
                CREATE TABLE IF NOT EXISTS pei_suggestions(id TEXT PRIMARY KEY,
                    record_id TEXT NOT NULL REFERENCES post_lesson_records(id),
                    student_id TEXT NOT NULL REFERENCES students(id),
                    status TEXT NOT NULL CHECK(status IN ('PENDING','APPROVED','REJECTED')),
                    body TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS pei_by_record ON pei_suggestions(record_id);
                CREATE INDEX IF NOT EXISTS pei_by_student ON pei_suggestions(student_id, status);
                CREATE TRIGGER IF NOT EXISTS decided_suggestion_frozen BEFORE UPDATE ON pei_suggestions
                    WHEN OLD.status<>'PENDING'
                    BEGIN SELECT RAISE(ABORT, 'decided suggestion is immutable'); END;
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
            # Ampliação da Spec 11: vínculo com turma/plano e contador de pistas.
            link_columns = {
                column[1] for column in await conn.execute_fetchall(
                    "PRAGMA table_info(practice_links)"
                )
            }
            if "classroom_id" not in link_columns:
                await conn.execute("ALTER TABLE practice_links ADD COLUMN classroom_id TEXT")
            if "simulation_id" not in link_columns:
                await conn.execute("ALTER TABLE practice_links ADD COLUMN simulation_id TEXT")
            if "hints_used" not in link_columns:
                await conn.execute(
                    "ALTER TABLE practice_links ADD COLUMN hints_used INTEGER NOT NULL DEFAULT 0"
                )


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
