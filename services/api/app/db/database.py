import asyncio
import sqlite3
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

T = TypeVar("T")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    object_key TEXT NOT NULL,
    title TEXT NOT NULL,
    authors_json TEXT NOT NULL DEFAULT '[]',
    year TEXT,
    abstract TEXT,
    page_count INTEGER NOT NULL DEFAULT 0,
    ingest_status TEXT NOT NULL DEFAULT 'queued',
    parse_quality TEXT NOT NULL DEFAULT 'good',
    quality_report_json TEXT NOT NULL DEFAULT '{}',
    categories_json TEXT NOT NULL DEFAULT '[]',
    difficulty_estimate TEXT NOT NULL DEFAULT 'intermediate',
    reading_level TEXT NOT NULL DEFAULT 'complete_beginner',
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    last_opened_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_papers_session ON papers(session_id);
CREATE INDEX IF NOT EXISTS idx_papers_expires ON papers(expires_at);

CREATE TABLE IF NOT EXISTS parsed_papers (
    paper_id TEXT PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    parsed_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS paper_analyses (
    paper_id TEXT PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    analysis_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lessons (
    paper_id TEXT PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    schema_version TEXT NOT NULL DEFAULT '1.0',
    lesson_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quizzes (
    paper_id TEXT PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    questions_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    question_id TEXT NOT NULL,
    answer_text TEXT,
    selected_option_index INTEGER,
    score REAL NOT NULL,
    is_correct INTEGER NOT NULL,
    feedback_json TEXT NOT NULL,
    attempted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS teach_backs (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    rubric_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_progress (
    paper_id TEXT PRIMARY KEY REFERENCES papers(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    current_stage INTEGER NOT NULL DEFAULT 1,
    completed_stages_json TEXT NOT NULL DEFAULT '[]',
    reading_level TEXT NOT NULL DEFAULT 'complete_beginner',
    last_opened_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    section_stage INTEGER NOT NULL DEFAULT 1,
    page_number INTEGER,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tutor_messages (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    section_stage INTEGER NOT NULL DEFAULT 1,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    citations_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS generation_jobs (
    id TEXT PRIMARY KEY,
    paper_id TEXT NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued',
    current_stage TEXT NOT NULL DEFAULT 'queued',
    progress_pct INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    token_usage_json TEXT NOT NULL DEFAULT '{}',
    started_at TEXT NOT NULL,
    finished_at TEXT
);
"""


class Database:
    """SQLite database with WAL mode enabled for concurrent single-VPS reads/writes."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_sync()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_sync(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()

    async def run(self, fn: Callable[[sqlite3.Connection], T]) -> T:
        def _exec() -> T:
            with self._connect() as conn:
                res = fn(conn)
                conn.commit()
                return res

        return await asyncio.to_thread(_exec)

    async def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> Optional[dict]:
        def _q(conn: sqlite3.Connection) -> Optional[dict]:
            row = conn.execute(query, params).fetchone()
            return dict(row) if row is not None else None

        return await self.run(_q)

    async def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[dict]:
        def _q(conn: sqlite3.Connection) -> list[dict]:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

        return await self.run(_q)

    async def execute(self, query: str, params: tuple[Any, ...] = ()) -> int:
        def _q(conn: sqlite3.Connection) -> int:
            cur = conn.execute(query, params)
            return cur.rowcount

        return await self.run(_q)
