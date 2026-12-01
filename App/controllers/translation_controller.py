# controllers/translation_controller.py
"""Dual-subtitle (original + English) contextual translation controller.

Owns the session's RollingContextBuffer and routes sentence interpretation
through QwenTranslationService (when configured via SUBTITLES_QWEN_URL or
configure_qwen) with graceful fallback to TranslationService.
"""

from __future__ import annotations

import os
import uuid

from interfaces.translation_provider import ITranslationProvider
from models.linguistic import ContextWindowConfig, LinguisticSentence
from services.context_buffer import RollingContextBuffer


class TranslationController:
    ENV_QWEN_URL = "SUBTITLES_QWEN_URL"
    ENV_QWEN_MODEL = "SUBTITLES_QWEN_MODEL"

    def __init__(
        self,
        provider: ITranslationProvider | None = None,
        context_config: ContextWindowConfig | None = None,
    ):
        self._enabled = False
        self._provider: ITranslationProvider | None = provider
        self._context_config = context_config or ContextWindowConfig()
        self._context_buffer = RollingContextBuffer(
            session_id=self._new_session_id(),
            config=self._context_config,
        )
        self._active_sentence_id: int | None = None

    # ── getters / properties ─────────────────────────────────────────
    @property
    def is_enabled(self) -> bool:
        return self._enabled

    @property
    def context_buffer(self) -> RollingContextBuffer:
        return self._context_buffer

    # ── configuration & lifecycle ────────────────────────────────────
    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        if not enabled and self._provider:
            self._provider.clear()

    def configure_qwen(self, base_url: str, model: str = "qwen"):
        """Switch translation backend to a self-hosted Qwen llama.cpp server."""
        from services.qwen_translation_service import QwenTranslationService
        from services.translation_service import TranslationService

        if self._provider is not None:
            self._provider.clear()
        self._provider = QwenTranslationService(
            base_url=base_url,
            model=model,
            fallback=TranslationService(),
        )

    def reset_session(self, session_id: str | None = None):
        """Start a fresh RollingContextBuffer for a new listening session."""
        if self._provider is not None:
            self._provider.clear()
        self._context_buffer = RollingContextBuffer(
            session_id=session_id or self._new_session_id(),
            config=self._context_config,
        )
        self._active_sentence_id = None

    # ── rolling context & sentence translation ───────────────────────
    def record_committed_caption(
        self,
        text: str,
        words: list | None = None,
        restarted: bool = True,
    ) -> LinguisticSentence:
        """Record or revise the active committed sentence in RollingContextBuffer."""
        start_sec = words[0].startTime if words else None
        end_sec = words[-1].endTime if words else None

        if not restarted and self._active_sentence_id is not None:
            updated = self._context_buffer.update_sentence(
                self._active_sentence_id,
                text=text,
                words=words,
                start_sec=start_sec,
                end_sec=end_sec,
                is_committed=True,
            )
            if updated is not None:
                return updated

        sentence = self._context_buffer.add_sentence(
            text=text,
            words=words,
            start_sec=start_sec,
            end_sec=end_sec,
            is_committed=True,
        )
        self._active_sentence_id = sentence.sentence_id
        return sentence

    def accept_translation(self, sentence_id: int, revision: int, translated: str) -> bool:
        """Store translation in the buffer only if sentence_id & revision still match."""
        return self._context_buffer.update_translation(sentence_id, revision, translated)

    def get_context_window(self, sentence_id: int) -> tuple[list[str], list[str]]:
        return self._context_buffer.get_context_window(sentence_id)

    def translate_sentence(
        self,
        sentence_id: int,
        revision: int,
        source_lang: str,
        callback,
    ):
        """Translate buffered sentence_id with rolling dialogue context.

        `callback(sentence_id, revision, translated_text)` fires on a BG thread.
        """
        if not self._enabled:
            return
        sentence = self._context_buffer.get_sentence(sentence_id)
        if sentence is None or sentence.revision != revision or not sentence.text:
            return
        preceding, following = self._context_buffer.get_context_window(sentence_id)
        provider = self._ensure_provider()
        provider.set_source_lang(source_lang)
        provider.translate_async(
            sentence.text,
            lambda translated, sid=sentence_id, rev=revision: callback(sid, rev, translated),
            preceding_context=preceding,
            following_context=following,
        )

    def translate(self, text: str, source_lang: str, callback):
        """Translate standalone subtitle text asynchronously (legacy API).
        callback(translated_text) called on a BG thread."""
        if not self._enabled:
            return
        provider = self._ensure_provider()
        provider.set_source_lang(source_lang)
        provider.translate_async(text, callback)

    # ── private helpers ──────────────────────────────────────────────
    def _ensure_provider(self) -> ITranslationProvider:
        if self._provider is None:
            qwen_url = os.environ.get(self.ENV_QWEN_URL, "").strip()
            if qwen_url:
                qwen_model = os.environ.get(self.ENV_QWEN_MODEL, "qwen").strip() or "qwen"
                from services.qwen_translation_service import QwenTranslationService
                from services.translation_service import TranslationService

                self._provider = QwenTranslationService(
                    base_url=qwen_url,
                    model=qwen_model,
                    fallback=TranslationService(),
                )
            else:
                from services.translation_service import TranslationService

                self._provider = TranslationService()
        return self._provider

    @staticmethod
    def _new_session_id() -> str:
        return f"sess-{uuid.uuid4().hex[:10]}"
