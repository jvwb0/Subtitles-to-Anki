"""Offline Stage 3a Wiktextract SQLite dictionary & inflection lookup (< 20 ms, 0 VRAM).

Reads the indexed SQLite database compiled by `tools/build_wiktextract_db.py`
from `kaikki.org` Portuguese Wiktextract dumps. Returns the exact same dict
shapes as `DefinitionService` so `SubtitleOverlay` and `DeckPicker` consume it
seamlessly with zero online latency.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading

from interfaces.definition_provider import IDefinitionProvider
from utils.app_logger import get_logger

logger = get_logger(__name__)

_DEFAULT_DB_PATH = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "data", "wiktextract_pt.db")
)
_PUNCT = " \t\n\r.,!?;:\"'()[]{}…¡¿«»—–"


class WiktextractService(IDefinitionProvider):
    """Fast, read-only offline SQLite lexicon backed by kaikki.org Wiktextract data."""

    ENV_DB_PATH = "SUBTITLES_WIKTEXTRACT_DB"

    def __init__(self, db_path: str | None = None, lang: str = "pt"):
        self._db_path = db_path or os.environ.get(self.ENV_DB_PATH, "").strip() or _DEFAULT_DB_PATH
        self._lang = lang
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None
        self._available: bool | None = None

    # ── getters / properties ─────────────────────────────────────────
    @property
    def db_path(self) -> str:
        return self._db_path

    def is_available(self, source_lang: str | None = None) -> bool:
        """True if the offline SQLite lexicon exists and matches source_lang."""
        if source_lang and source_lang != self._lang:
            return False
        if self._available is not None:
            return self._available
        if not os.path.isfile(self._db_path):
            self._available = False
            return False
        try:
            conn = self._get_conn()
            row = conn.execute("SELECT 1 FROM entries LIMIT 1").fetchone()
            self._available = row is not None
        except sqlite3.Error:
            logger.warning("Offline Wiktextract DB unreadable at %s", self._db_path, exc_info=True)
            self._available = False
        return self._available

    # ── public IDefinitionProvider API ───────────────────────────────
    def fetch_definition(self, word: str, source_lang: str, target_lang: str) -> dict:
        if not self.is_available(source_lang):
            return self._miss(word, source_lang, target_lang, "Offline lexicon unavailable")

        cleaned = (word or "").strip(_PUNCT)
        if not cleaned:
            return self._miss(word, source_lang, target_lang, "Empty word")

        entry, infl_note, base_word = self._lookup_entry_with_inflection(cleaned)
        if entry is None:
            return self._miss(word, source_lang, target_lang, "Not found in offline lexicon")

        grammar = entry.get("partOfSpeech", "")
        senses = entry.get("senses") or []
        first_def = senses[0].get("definition", "").strip() if senses else ""
        if not first_def:
            return self._miss(word, source_lang, target_lang, "No senses in offline lexicon")

        if infl_note and base_word:
            definition = f"{infl_note}\n\nMeaning ({base_word}): {first_def}"
        else:
            definition = first_def

        return {
            "word": word,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "definition": definition,
            "grammar": grammar,
            "error": None,
            "source": "wiktextract_sqlite",
        }

    def fetch_details(self, word: str, source_lang: str, target_lang: str) -> dict:
        if not self.is_available(source_lang):
            return {
                "word": word,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "details": {},
                "error": "Offline lexicon unavailable",
            }

        cleaned = (word or "").strip(_PUNCT)
        if not cleaned:
            return {
                "word": word,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "details": {},
                "error": "Empty word",
            }

        entry, infl_note, base_word = self._lookup_entry_with_inflection(cleaned)
        if entry is None:
            return {
                "word": word,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "details": {},
                "error": "Not found in offline lexicon",
            }

        details = dict(entry)
        if infl_note and base_word:
            note = {"definition": f'inflection of "{base_word}"', "tags": ["inflection"]}
            details["senses"] = [note] + list(details.get("senses") or [])

        return {
            "word": word,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "details": details,
            "error": None,
            "source": "wiktextract_sqlite",
        }

    def close(self):
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except sqlite3.Error:
                    pass
                self._conn = None

    # ── private helpers ──────────────────────────────────────────────
    def _get_conn(self) -> sqlite3.Connection:
        with self._lock:
            if self._conn is None:
                self._conn = sqlite3.connect(
                    f"file:{self._db_path}?mode=ro",
                    uri=True,
                    check_same_thread=False,
                )
            return self._conn

    def _lookup_entry_with_inflection(self, cleaned: str) -> tuple[dict | None, str, str]:
        """Return (entry_dict, inflection_desc, base_lemma) following inflections when needed."""
        low = cleaned.lower()
        conn = self._get_conn()
        with self._lock:
            rows = conn.execute(
                "SELECT word, pos, entry_json FROM entries WHERE word_lower=? LIMIT 6",
                (low,),
            ).fetchall()

        direct_entry = self._pick_best_entry(rows, cleaned)
        if direct_entry is not None and not self._is_pure_inflection_entry(direct_entry):
            return direct_entry, "", ""

        # Check reverse inflection index (e.g. "fiz" -> "fazer")
        with self._lock:
            infl_row = conn.execute(
                "SELECT lemma_lower, form_of_desc FROM inflections WHERE form_lower=? LIMIT 1",
                (low,),
            ).fetchone()

        if infl_row is not None:
            lemma_lower, form_desc = infl_row
            with self._lock:
                base_rows = conn.execute(
                    "SELECT word, pos, entry_json FROM entries WHERE word_lower=? LIMIT 6",
                    (lemma_lower,),
                ).fetchall()
            base_entry = self._pick_best_entry(base_rows, lemma_lower)
            if base_entry is not None:
                return base_entry, form_desc, lemma_lower

        return direct_entry, "", ""

    @staticmethod
    def _pick_best_entry(rows: list[tuple], original_word: str) -> dict | None:
        if not rows:
            return None
        # Prefer lowercase common entries (e.g. sentence-initial "Eu" -> "eu" = "I",
        # not a rare capitalized honorific/proper-noun entry).
        lower_target = original_word.lower()
        scored: list[tuple[int, dict]] = []
        for w, pos, raw_json in rows:
            try:
                parsed = json.loads(raw_json)
            except json.JSONDecodeError:
                continue
            senses = parsed.get("senses") or []
            first_def = (senses[0].get("definition") or "").lower() if senses else ""
            score = 0
            if w == lower_target:
                score += 4
            if not WiktextractService._is_pure_inflection_entry(parsed):
                score += 3
            if pos and pos.lower() != "name":
                score += 2
            if "honorific" in first_def or "letter-case" in first_def:
                score -= 5
            scored.append((score, parsed))
        if not scored:
            return None
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[0][1]

    @staticmethod
    def _is_pure_inflection_entry(entry: dict) -> bool:
        senses = entry.get("senses") or []
        if not senses:
            return True
        first = (senses[0].get("definition") or "").lower().strip()
        tags = {str(t).lower() for t in (senses[0].get("tags") or [])}
        return "form-of" in tags or first.startswith(("inflection of ", "plural of ", "singular of "))

    @staticmethod
    def _miss(word: str, src: str, tgt: str, err: str) -> dict:
        return {
            "word": word,
            "source_lang": src,
            "target_lang": tgt,
            "definition": "",
            "grammar": "",
            "error": err,
        }
