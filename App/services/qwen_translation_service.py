"""Self-hosted context-aware sentence interpretation via Qwen (llama.cpp server).

Calls a local or home-server `llama-server` OpenAI-compatible HTTP endpoint
(e.g. Qwen2.5-3B or Qwen3-4B quantized GGUF on the Predator GTX 1660 Ti) with
rolling dialogue context and KV-cache prefix reuse (`cache_prompt: true`).
Degrades gracefully to an optional fallback provider when the server is offline.
"""

from __future__ import annotations

import re
import sqlite3
import threading

import httpx

from interfaces.translation_provider import ITranslationProvider
from services.cache_service import CacheService, hash_context
from utils.app_logger import get_logger

logger = get_logger(__name__)

_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)

_LANG_LABELS = {
    "pt": "Brazilian Portuguese",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
}

_SYSTEM_PROMPT = (
    "You are a live subtitle interpreter. Translate ONLY the current spoken "
    "line into natural, idiomatic English that matches the scene's tone, slang, "
    "profanity, and register. Use the surrounding dialogue lines strictly as "
    "context for pronouns, idioms, and meaning; never translate the context "
    "lines. Output ONLY the single English subtitle line with no quotes, no "
    "notes, and no explanations."
)


class QwenTranslationService(ITranslationProvider):
    """Context-aware subtitle interpreter backed by a self-hosted llama.cpp Qwen server."""

    PROVIDER_ID = "qwen_llama_cpp"
    DEBOUNCE_SEC = 0.25
    REQUEST_TIMEOUT_SEC = 4.0
    MAX_TOKENS = 96

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        model: str = "qwen",
        fallback: ITranslationProvider | None = None,
        timeout_sec: float = REQUEST_TIMEOUT_SEC,
        cache=None,
    ):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._fallback = fallback
        self._timeout_sec = timeout_sec
        self._cache = cache
        self._source_lang = "pt"

        self._lock = threading.Lock()
        self._pending_text: str | None = None
        self._pending_preceding: list[str] = []
        self._pending_following: list[str] = []
        self._pending_callback = None
        self._timer: threading.Timer | None = None
        self._last_key: tuple[str, str, str] | None = None
        self._last_translation: str = ""
        self._client = httpx.Client(timeout=self._timeout_sec)

    # ── getters / properties ─────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def model(self) -> str:
        return self._model

    # ── public API ───────────────────────────────────────────────────
    def set_source_lang(self, lang_code: str):
        with self._lock:
            self._source_lang = lang_code if lang_code and lang_code != "en" else "auto"
        if self._fallback is not None:
            self._fallback.set_source_lang(lang_code)

    def health_check(self, timeout_sec: float = 1.5) -> bool:
        """Return True if the llama.cpp server responds healthy."""
        try:
            resp = self._client.get(f"{self._base_url}/health", timeout=timeout_sec)
            if resp.status_code == 200:
                return True
            resp = self._client.get(f"{self._base_url}/v1/models", timeout=timeout_sec)
            return resp.status_code == 200
        except Exception:
            return False

    def translate_async(
        self,
        text: str,
        callback,
        preceding_context: list[str] | None = None,
        following_context: list[str] | None = None,
    ):
        """Debounced context-aware interpretation; supersedes stale pending requests."""
        prec = list(preceding_context or ())
        foll = list(following_context or ())
        ctx_hash = hash_context(prec, foll)

        with self._lock:
            self._pending_text = text
            self._pending_preceding = prec
            self._pending_following = foll
            self._pending_callback = callback

            if self._timer is not None:
                self._timer.cancel()

            key = (text.strip(), self._source_lang, ctx_hash)
            if key == self._last_key and self._last_translation:
                cb, cached = callback, self._last_translation
                threading.Thread(target=lambda: cb(cached), daemon=True).start()
                return

            self._timer = threading.Timer(self.DEBOUNCE_SEC, self._do_translate)
            self._timer.daemon = True
            self._timer.start()

    def clear(self):
        with self._lock:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            self._pending_text = None
            self._pending_preceding = []
            self._pending_following = []
            self._pending_callback = None
            self._last_key = None
            self._last_translation = ""
        if self._fallback is not None:
            self._fallback.clear()

    def close(self):
        self.clear()
        try:
            self._client.close()
        except Exception:
            logger.debug("Error closing Qwen HTTP client", exc_info=True)

    # ── private helpers ──────────────────────────────────────────────
    def _get_cache(self):
        return self._cache if self._cache is not None else CacheService.get()

    def _do_translate(self):
        with self._lock:
            text = self._pending_text
            prec = list(self._pending_preceding)
            foll = list(self._pending_following)
            callback = self._pending_callback
            src = self._source_lang
            if text is None or callback is None:
                return

        cleaned = text.strip()
        if not cleaned:
            callback("")
            return

        ctx_hash = hash_context(prec, foll)
        cache = self._get_cache()
        try:
            cached = cache.get_context_translation(
                cleaned, src, "en", ctx_hash, self.PROVIDER_ID, self._model
            )
        except sqlite3.Error:
            logger.exception("Could not read context translation cache")
            cached = None

        if cached:
            with self._lock:
                self._last_key = (cleaned, src, ctx_hash)
                self._last_translation = cached
            callback(cached)
            return

        result = self._request_qwen(cleaned, src, prec, foll)
        if result:
            with self._lock:
                self._last_key = (cleaned, src, ctx_hash)
                self._last_translation = result
            try:
                cache.save_context_translation(
                    cleaned, src, "en", ctx_hash, self.PROVIDER_ID, self._model, result
                )
            except sqlite3.Error:
                logger.exception("Could not save context translation cache")
            callback(result)
            return

        # Graceful degradation when local/home-server Qwen is unreachable
        if self._fallback is not None:
            logger.info("Qwen server unavailable; falling back to %s", type(self._fallback).__name__)
            self._fallback.set_source_lang(src)
            self._fallback.translate_async(
                cleaned,
                callback,
                preceding_context=prec,
                following_context=foll,
            )
            return

        callback("Translation unavailable")

    def _request_qwen(
        self,
        text: str,
        src_lang: str,
        preceding: list[str],
        following: list[str],
    ) -> str | None:
        user_msg = self._build_user_prompt(text, src_lang, preceding, following)
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.1,
            "max_tokens": self.MAX_TOKENS,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            resp = self._client.post(
                f"{self._base_url}/v1/chat/completions",
                json=payload,
                timeout=self._timeout_sec,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = data["choices"][0]["message"]["content"]
            return self._clean_output(raw)
        except Exception:
            logger.warning("Qwen translation request to %s failed", self._base_url, exc_info=True)
            return None

    @staticmethod
    def _build_user_prompt(
        text: str,
        src_lang: str,
        preceding: list[str],
        following: list[str],
    ) -> str:
        lang_name = _LANG_LABELS.get(src_lang, src_lang or "source language")
        parts: list[str] = []
        if preceding:
            parts.append("Previous dialogue:\n" + "\n".join(f"- {line}" for line in preceding))
        parts.append(f"Current {lang_name} line to interpret:\n{text}")
        if following:
            parts.append("Following dialogue:\n" + "\n".join(f"- {line}" for line in following))
        return "\n\n".join(parts)

    @staticmethod
    def _clean_output(raw: str) -> str | None:
        if not raw:
            return None
        text = _THINK_RE.sub("", raw).strip()
        # Take first non-empty line in case the model appends a stray note
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            return None
        line = lines[0]
        if len(line) >= 2 and line[0] == line[-1] and line[0] in ('"', "'"):
            line = line[1:-1].strip()
        return line or None
