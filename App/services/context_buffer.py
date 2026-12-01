"""Thread-safe rolling dialogue context buffer.

Maintains reconstructed LinguisticSentence objects independently of
CaptionBuilder and SubtitleOverlay display expiry so that translation and
linguistic disambiguation always have configurable preceding/following context.
"""

from __future__ import annotations

from collections import deque
import threading
from typing import Any

from models.linguistic import ContextWindowConfig, LinguisticSentence
from utils.app_logger import get_logger

logger = get_logger(__name__)


class RollingContextBuffer:
    """Bounded, thread-safe ring buffer of dialogue sentences for one session."""

    def __init__(
        self,
        session_id: str,
        config: ContextWindowConfig | None = None,
    ):
        self._session_id = session_id
        self._config = config or ContextWindowConfig()
        self._lock = threading.Lock()
        self._sentences: deque[LinguisticSentence] = deque(
            maxlen=max(1, self._config.max_buffer_sentences)
        )
        self._next_sentence_id = 1

    # ── getters / properties ─────────────────────────────────────────
    @property
    def session_id(self) -> str:
        return self._session_id

    @property
    def config(self) -> ContextWindowConfig:
        return self._config

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._sentences)

    def __len__(self) -> int:
        return self.size

    # ── public CRUD / query API ──────────────────────────────────────
    def add_sentence(
        self,
        text: str,
        words: list[Any] | None = None,
        start_sec: float | None = None,
        end_sec: float | None = None,
        is_committed: bool = True,
        speaker: str | None = None,
    ) -> LinguisticSentence:
        """Append a new sentence with a monotonic sentence_id and revision 1."""
        cleaned = text.strip()
        with self._lock:
            sentence = LinguisticSentence(
                session_id=self._session_id,
                sentence_id=self._next_sentence_id,
                revision=1,
                text=cleaned,
                words=list(words) if words is not None else [],
                start_sec=start_sec,
                end_sec=end_sec,
                translation=None,
                is_committed=is_committed,
                speaker=speaker,
            )
            self._next_sentence_id += 1
            self._sentences.append(sentence)
            return sentence

    def update_sentence(
        self,
        sentence_id: int,
        text: str,
        words: list[Any] | None = None,
        start_sec: float | None = None,
        end_sec: float | None = None,
        is_committed: bool | None = None,
    ) -> LinguisticSentence | None:
        """Revise an existing sentence in place and increment its revision."""
        with self._lock:
            sentence = self._find_unlocked(sentence_id)
            if sentence is None:
                return None
            sentence.text = text.strip()
            if words is not None:
                sentence.words = list(words)
            if start_sec is not None:
                sentence.start_sec = start_sec
            if end_sec is not None:
                sentence.end_sec = end_sec
            if is_committed is not None:
                sentence.is_committed = is_committed
            sentence.revision += 1
            sentence.translation = None
            return sentence

    def update_translation(
        self,
        sentence_id: int,
        revision: int,
        translation: str,
    ) -> bool:
        """Attach a translation only if sentence_id exists and revision matches.

        Returns False if the sentence was evicted, not found, or superseded by a
        newer revision.
        """
        with self._lock:
            sentence = self._find_unlocked(sentence_id)
            if sentence is None:
                logger.debug("Ignoring translation for unknown sentence_id=%s", sentence_id)
                return False
            if sentence.revision != revision:
                logger.debug(
                    "Ignoring stale translation for sentence_id=%s (got rev=%s, current rev=%s)",
                    sentence_id,
                    revision,
                    sentence.revision,
                )
                return False
            sentence.translation = translation
            return True

    def get_sentence(self, sentence_id: int) -> LinguisticSentence | None:
        """Return the sentence matching sentence_id, or None if not in buffer."""
        with self._lock:
            return self._find_unlocked(sentence_id)

    def get_recent_sentences(self, limit: int | None = None) -> list[LinguisticSentence]:
        """Return buffered sentences in chronological order (optionally last `limit`)."""
        with self._lock:
            items = list(self._sentences)
        if limit is not None and limit >= 0:
            return items[-limit:] if limit > 0 else []
        return items

    def get_context_window(self, sentence_id: int) -> tuple[list[str], list[str]]:
        """Return (preceding_texts, following_texts) around sentence_id.

        Respects config.preceding_sentences, config.following_sentences, and
        config.max_context_chars, prioritizing sentences closest to the target.
        """
        with self._lock:
            items = list(self._sentences)

        target_idx = -1
        for idx, item in enumerate(items):
            if item.sentence_id == sentence_id:
                target_idx = idx
                break
        if target_idx == -1:
            return [], []

        prec_limit = max(0, self._config.preceding_sentences)
        foll_limit = max(0, self._config.following_sentences)
        max_chars = max(0, self._config.max_context_chars)

        prec_start = max(0, target_idx - prec_limit)
        prec_candidates = [s.text for s in items[prec_start:target_idx] if s.text]
        foll_candidates = [
            s.text for s in items[target_idx + 1 : target_idx + 1 + foll_limit] if s.text
        ]

        return self._fit_within_char_budget(prec_candidates, foll_candidates, max_chars)

    def clear(self) -> None:
        """Remove all buffered sentences while keeping sentence_id monotonic."""
        with self._lock:
            self._sentences.clear()

    # ── private helpers ──────────────────────────────────────────────
    def _find_unlocked(self, sentence_id: int) -> LinguisticSentence | None:
        for sentence in reversed(self._sentences):
            if sentence.sentence_id == sentence_id:
                return sentence
        return None

    @staticmethod
    def _fit_within_char_budget(
        prec_candidates: list[str],
        foll_candidates: list[str],
        max_chars: int,
    ) -> tuple[list[str], list[str]]:
        """Select closest preceding/following sentences that fit within max_chars."""
        if max_chars <= 0:
            return [], []

        # Walk outward from the target sentence (nearest preceding, nearest following, ...)
        # so immediate dialogue context is preserved when the budget is tight.
        prec_rev = list(reversed(prec_candidates))
        chosen_prec_rev: list[str] = []
        chosen_foll: list[str] = []

        used_chars = 0
        p_idx = 0
        f_idx = 0

        while p_idx < len(prec_rev) or f_idx < len(foll_candidates):
            progressed = False
            if p_idx < len(prec_rev):
                cand = prec_rev[p_idx]
                p_idx += 1
                if used_chars + len(cand) <= max_chars:
                    chosen_prec_rev.append(cand)
                    used_chars += len(cand)
                    progressed = True
            if f_idx < len(foll_candidates):
                cand = foll_candidates[f_idx]
                f_idx += 1
                if used_chars + len(cand) <= max_chars:
                    chosen_foll.append(cand)
                    used_chars += len(cand)
                    progressed = True
            if not progressed:
                break

        chosen_prec_rev.reverse()
        return chosen_prec_rev, chosen_foll
