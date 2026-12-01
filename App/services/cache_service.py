from datetime import datetime, timezone
import hashlib
import sqlite3
import json
import os
import threading

from interfaces.cache_repository import ICacheRepository

_DB_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "word_cache.db")
)


def hash_text(text: str) -> str:
    """Stable short SHA-256 hash of normalized text for cache keys."""
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]


def hash_context(
    preceding: list[str] | tuple[str, ...] | None = None,
    following: list[str] | tuple[str, ...] | None = None,
) -> str:
    """Stable hash of surrounding dialogue context."""
    prec = [s.strip() for s in (preceding or ()) if s and s.strip()]
    foll = [s.strip() for s in (following or ()) if s and s.strip()]
    payload = "\x1e".join(prec) + "\x1f" + "\x1e".join(foll)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class CacheService(ICacheRepository):
    _instance = None
    _class_lock = threading.Lock()

    @classmethod
    def get(cls):
        if cls._instance is None:
            with cls._class_lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def __init__(self, db_path: str = _DB_PATH):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._init_tables()

    def _init_tables(self):
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS definitions (
                word  TEXT NOT NULL,
                lang  TEXT NOT NULL,
                simple TEXT,
                detail TEXT,
                PRIMARY KEY (word, lang)
            );
            CREATE TABLE IF NOT EXISTS translations (
                text        TEXT NOT NULL,
                source_lang TEXT NOT NULL,
                target_lang TEXT NOT NULL,
                result      TEXT NOT NULL,
                PRIMARY KEY (text, source_lang, target_lang)
            );
            CREATE TABLE IF NOT EXISTS context_translations (
                source_lang   TEXT NOT NULL,
                target_lang   TEXT NOT NULL,
                source_hash   TEXT NOT NULL,
                context_hash  TEXT NOT NULL,
                provider      TEXT NOT NULL,
                model_version TEXT NOT NULL,
                source_text   TEXT NOT NULL,
                result        TEXT NOT NULL,
                created_at    TEXT NOT NULL,
                PRIMARY KEY (source_lang, target_lang, source_hash, context_hash, provider, model_version)
            );
            CREATE TABLE IF NOT EXISTS context_resolutions (
                source_lang   TEXT NOT NULL,
                target_lang   TEXT NOT NULL,
                clicked_form  TEXT NOT NULL,
                sentence_hash TEXT NOT NULL,
                context_hash  TEXT NOT NULL,
                provider      TEXT NOT NULL,
                model_version TEXT NOT NULL,
                payload_json  TEXT NOT NULL,
                created_at    TEXT NOT NULL,
                PRIMARY KEY (
                    source_lang, target_lang, clicked_form,
                    sentence_hash, context_hash, provider, model_version
                )
            );
        """)
        self._conn.commit()

    # ── definitions ──────────────────────────────────────────────────

    def get_definition(self, word: str, lang: str) -> tuple:
        """Returns (simple_dict, detail_dict). Either may be None if not cached."""
        with self._lock:
            row = self._conn.execute(
                "SELECT simple, detail FROM definitions WHERE word=? AND lang=?",
                (word.lower(), lang),
            ).fetchone()
        if not row:
            return None, None
        simple = json.loads(row[0]) if row[0] else None
        detail = json.loads(row[1]) if row[1] else None
        return simple, detail

    def save_simple(self, word: str, lang: str, result: dict):
        with self._lock:
            self._conn.execute(
                """INSERT INTO definitions (word, lang, simple) VALUES (?, ?, ?)
                   ON CONFLICT(word, lang) DO UPDATE SET simple=excluded.simple""",
                (word.lower(), lang, json.dumps(result)),
            )
            self._conn.commit()

    def save_detail(self, word: str, lang: str, result: dict):
        with self._lock:
            self._conn.execute(
                """INSERT INTO definitions (word, lang, detail) VALUES (?, ?, ?)
                   ON CONFLICT(word, lang) DO UPDATE SET detail=excluded.detail""",
                (word.lower(), lang, json.dumps(result)),
            )
            self._conn.commit()

    # ── translations ─────────────────────────────────────────────────

    def get_translation(self, text: str, src: str, tgt: str) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT result FROM translations WHERE text=? AND source_lang=? AND target_lang=?",
                (text.strip(), src, tgt),
            ).fetchone()
        return row[0] if row else None

    def save_translation(self, text: str, src: str, tgt: str, result: str):
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO translations (text, source_lang, target_lang, result) VALUES (?, ?, ?, ?)",
                (text.strip(), src, tgt, result),
            )
            self._conn.commit()

    def get_context_translation(
        self,
        text: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
    ) -> str | None:
        src_hash = hash_text(text)
        with self._lock:
            row = self._conn.execute(
                """SELECT result FROM context_translations
                   WHERE source_lang=? AND target_lang=? AND source_hash=?
                     AND context_hash=? AND provider=? AND model_version=?""",
                (src, tgt, src_hash, context_hash, provider, model_version),
            ).fetchone()
        return row[0] if row else None

    def save_context_translation(
        self,
        text: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
        result: str,
    ):
        src_hash = hash_text(text)
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                """INSERT OR REPLACE INTO context_translations
                   (source_lang, target_lang, source_hash, context_hash,
                    provider, model_version, source_text, result, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (src, tgt, src_hash, context_hash, provider, model_version, text.strip(), result, now),
            )
            self._conn.commit()

    # ── context resolutions (Stage 3b) ───────────────────────────────

    def get_context_resolution(
        self,
        clicked_form: str,
        sentence: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
    ) -> dict | None:
        sent_hash = hash_text(sentence)
        with self._lock:
            row = self._conn.execute(
                """SELECT payload_json FROM context_resolutions
                   WHERE source_lang=? AND target_lang=? AND clicked_form=?
                     AND sentence_hash=? AND context_hash=?
                     AND provider=? AND model_version=?""",
                (src, tgt, clicked_form.strip().lower(), sent_hash, context_hash, provider, model_version),
            ).fetchone()
        return json.loads(row[0]) if row else None

    def save_context_resolution(
        self,
        clicked_form: str,
        sentence: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
        payload: dict,
    ):
        sent_hash = hash_text(sentence)
        now = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._conn.execute(
                """INSERT OR REPLACE INTO context_resolutions
                   (source_lang, target_lang, clicked_form, sentence_hash,
                    context_hash, provider, model_version, payload_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    src,
                    tgt,
                    clicked_form.strip().lower(),
                    sent_hash,
                    context_hash,
                    provider,
                    model_version,
                    json.dumps(payload, ensure_ascii=False),
                    now,
                ),
            )
            self._conn.commit()

    # ── stats ────────────────────────────────────────────────────────

    def stats(self) -> tuple[int, int]:
        """Returns (n_definitions, n_translations)."""
        with self._lock:
            n_def = self._conn.execute("SELECT COUNT(*) FROM definitions").fetchone()[0]
            n_tr  = self._conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0]
        return n_def, n_tr
