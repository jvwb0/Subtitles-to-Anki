"""Stage 3b contextual word/chunk sense resolver backed by self-hosted Qwen (llama.cpp).

Restricted strictly to tasks deterministic dictionaries cannot solve:
- Disambiguating which sense fits the current dialogue scene (e.g. manga, fui)
- Explaining colloquial/idiomatic/pragmatic nuance and tone
- Generating one fresh everyday Brazilian Portuguese learning example distinct
  from the verbatim source subtitle sentence

Every response passes a deterministic anti-hallucination validation gate before
returning to the UI or Anki preview.
"""

from __future__ import annotations

import json
import re
import sqlite3

import httpx

from interfaces.sense_resolver import ISenseResolver
from services.cache_service import CacheService, hash_context
from utils.app_logger import get_logger

logger = get_logger(__name__)

_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")

_SYSTEM_PROMPT = (
    "You are a contemporary spoken Brazilian Portuguese linguistics assistant. "
    "Given a clicked word or expression, its exact subtitle sentence, and optional "
    "surrounding dialogue, return ONLY a compact JSON object with these exact keys:\n"
    '  "contextual_meaning": strictly a concise 2-8 word English gloss of ONLY the '
    "clicked target word or expression in THIS scene — NEVER translate or summarize "
    "the whole sentence (required),\n"
    '  "canonical_form": lemma or fixed chunk (e.g. "dar mole", "estar"), or "",\n'
    '  "usage_note": brief 1-sentence note on nuance, register, slang, or tone, or "",\n'
    '  "learning_example_pt": one NEW everyday spoken Brazilian Portuguese example '
    "sentence DIFFERENT from the source sentence, or \"\",\n"
    '  "learning_example_en": natural English translation of learning_example_pt, or "".\n'
    "Rules: contextual_meaning must be a 2-8 word gloss of ONLY the target word or "
    "expression, never a translation or summary of the full sentence. "
    "Never rewrite or copy the source sentence into learning_example_pt. "
    "Never invent IPA, region tags, or grammar if unsure — leave optional keys as \"\"."
)

_QUICK_ACTION_SYSTEM_PROMPT = (
    "You are a concise contemporary spoken Brazilian Portuguese tutor for an English "
    "speaker. Answer directly in plain text with no preamble, no markdown headers, and "
    "no invented facts."
)

QUICK_ACTION_PROMPTS: dict[str, str] = {
    "why_here": (
        "Explain why this exact word or phrase is used here and its tone/nuance in "
        "this exact scene. Maximum 2 short sentences."
    ),
    "street_vs_formal": (
        "Compare the everyday spoken Brazilian Portuguese form with the neutral/formal "
        "written equivalent. Maximum 2 short lines."
    ),
    "fresh_example": (
        "Give ONE brand-new everyday spoken Brazilian Portuguese example sentence "
        "DIFFERENT from the source sentence, followed by its natural English translation."
    ),
    "compare_synonyms": (
        "Contrast 2-3 natural Brazilian Portuguese near-synonyms and when to pick each. "
        "Maximum 2 short lines."
    ),
}


class QwenSenseService(ISenseResolver):
    """Async-friendly contextual sense resolver talking to llama-server."""

    PROVIDER_ID = "qwen_llama_cpp"
    REQUEST_TIMEOUT_SEC = 5.0
    MAX_TOKENS = 220
    QUICK_ACTION_MAX_TOKENS = 140
    QUICK_ACTION_PROMPTS = QUICK_ACTION_PROMPTS

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        model: str = "qwen",
        timeout_sec: float = REQUEST_TIMEOUT_SEC,
        cache=None,
    ):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_sec = timeout_sec
        self._cache = cache
        self._client = httpx.Client(timeout=self._timeout_sec)

    # ── getters / properties ─────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def model(self) -> str:
        return self._model

    # ── public API ───────────────────────────────────────────────────
    def health_check(self, timeout_sec: float = 1.5) -> bool:
        try:
            resp = self._client.get(f"{self._base_url}/health", timeout=timeout_sec)
            if resp.status_code == 200:
                return True
            resp = self._client.get(f"{self._base_url}/v1/models", timeout=timeout_sec)
            return resp.status_code == 200
        except Exception:
            return False

    def resolve(
        self,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        tgt_lang: str = "en",
        preceding_context: list[str] | tuple[str, ...] = (),
        following_context: list[str] | tuple[str, ...] = (),
        attested_senses: list[str] | tuple[str, ...] = (),
    ) -> dict | None:
        cleaned_word = (clicked_form or "").strip()
        cleaned_sent = (source_sentence or "").strip()
        if not cleaned_word or not cleaned_sent:
            return None

        prec = [s.strip() for s in preceding_context if s and s.strip()]
        foll = [s.strip() for s in following_context if s and s.strip()]
        ctx_hash = hash_context(prec, foll)
        cache = self._get_cache()

        try:
            cached = cache.get_context_resolution(
                cleaned_word, cleaned_sent, src_lang, tgt_lang, ctx_hash, self.PROVIDER_ID, self._model
            )
        except sqlite3.Error:
            logger.exception("Could not read context resolution cache")
            cached = None
        if cached:
            return cached

        raw = self._request_qwen(
            cleaned_word, cleaned_sent, src_lang, tgt_lang, prec, foll, list(attested_senses)
        )
        validated = self._validate_response(raw, cleaned_sent, self._model)
        if validated is None:
            return None

        try:
            cache.save_context_resolution(
                cleaned_word,
                cleaned_sent,
                src_lang,
                tgt_lang,
                ctx_hash,
                self.PROVIDER_ID,
                self._model,
                validated,
            )
        except sqlite3.Error:
            logger.exception("Could not save context resolution cache")
        return validated

    def ask_quick_action(
        self,
        action_id: str,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        preceding_context: list[str] | tuple[str, ...] = (),
    ) -> str | None:
        instruction = QUICK_ACTION_PROMPTS.get(action_id)
        cleaned_word = (clicked_form or "").strip()
        cleaned_sent = (source_sentence or "").strip()
        if instruction is None or not cleaned_word:
            return None

        prec = [s.strip() for s in preceding_context if s and s.strip()]
        parts = [f"Target item ({src_lang}): {cleaned_word}"]
        if cleaned_sent:
            parts.append(f"Source sentence: {cleaned_sent}")
        if prec:
            parts.append("Preceding dialogue:\n" + "\n".join(f"- {s}" for s in prec))
        parts.append(f"Task: {instruction}")

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": _QUICK_ACTION_SYSTEM_PROMPT},
                {"role": "user", "content": "\n\n".join(parts)},
            ],
            "temperature": 0.15,
            "max_tokens": self.QUICK_ACTION_MAX_TOKENS,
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
            raw = resp.json()["choices"][0]["message"]["content"]
        except Exception:
            logger.warning(
                "Qwen quick action %r failed for %r at %s",
                action_id,
                cleaned_word,
                self._base_url,
                exc_info=True,
            )
            return None

        if not isinstance(raw, str):
            return None
        cleaned = _THINK_RE.sub("", raw).strip()
        return cleaned or None

    def close(self):
        try:
            self._client.close()
        except Exception:
            logger.debug("Error closing QwenSenseService HTTP client", exc_info=True)

    # ── private helpers ──────────────────────────────────────────────
    def _get_cache(self):
        return self._cache if self._cache is not None else CacheService.get()

    def _request_qwen(
        self,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        tgt_lang: str,
        preceding: list[str],
        following: list[str],
        attested_senses: list[str],
    ) -> str | None:
        user_msg = self._build_user_prompt(
            clicked_form, source_sentence, src_lang, tgt_lang, preceding, following, attested_senses
        )
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            "temperature": 0.1,
            "max_tokens": self.MAX_TOKENS,
            "cache_prompt": True,
            "response_format": {"type": "json_object"},
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            resp = self._client.post(
                f"{self._base_url}/v1/chat/completions",
                json=payload,
                timeout=self._timeout_sec,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            logger.warning("Qwen sense resolution request to %s failed", self._base_url, exc_info=True)
            return None

    @staticmethod
    def _build_user_prompt(
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        tgt_lang: str,
        preceding: list[str],
        following: list[str],
        attested_senses: list[str],
    ) -> str:
        parts = [
            f"Target item ({src_lang} -> {tgt_lang}): {clicked_form}",
            f"Source sentence: {source_sentence}",
        ]
        if preceding:
            parts.append("Preceding dialogue:\n" + "\n".join(f"- {s}" for s in preceding))
        if following:
            parts.append("Following dialogue:\n" + "\n".join(f"- {s}" for s in following))
        if attested_senses:
            top = attested_senses[:5]
            parts.append("Known dictionary senses:\n" + "\n".join(f"- {s}" for s in top))
        return "\n\n".join(parts)

    @classmethod
    def _validate_response(cls, raw: str | None, source_sentence: str, model: str) -> dict | None:
        """Deterministic anti-hallucination gate for Stage 3b JSON payloads."""
        if not raw:
            return None
        cleaned = _THINK_RE.sub("", raw).strip()
        cleaned = _CODE_FENCE_RE.sub("", cleaned).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Attempt extracting the first JSON object if surrounded by stray prose
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start == -1 or end <= start:
                return None
            try:
                data = json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                return None

        if not isinstance(data, dict):
            return None

        meaning = cls._clean_str(data.get("contextual_meaning"))
        if not meaning:
            return None

        canonical = cls._clean_str(data.get("canonical_form"))
        usage_note = cls._clean_str(data.get("usage_note"))
        ex_pt = cls._clean_str(data.get("learning_example_pt"))
        ex_en = cls._clean_str(data.get("learning_example_en"))

        # Enforce BR Language v1.0 rule: learning example must never duplicate source sentence
        if ex_pt and cls._norm(ex_pt) == cls._norm(source_sentence):
            ex_pt = ""
            ex_en = ""
        elif bool(ex_pt) != bool(ex_en):
            # Matched pairs only
            ex_pt = ""
            ex_en = ""

        return {
            "stage": "enriched",
            "contextual_meaning": meaning,
            "canonical_form": canonical,
            "usage_note": usage_note,
            "learning_example_pt": ex_pt,
            "learning_example_en": ex_en,
            "provider": cls.PROVIDER_ID,
            "model": model,
            "inferred": True,
        }

    @staticmethod
    def _clean_str(value) -> str:
        if not isinstance(value, str):
            return ""
        return _WS_RE.sub(" ", value).strip()

    @staticmethod
    def _norm(text: str) -> str:
        return _WS_RE.sub(" ", text.strip().lower()).strip(" .,!?;:\"'")
