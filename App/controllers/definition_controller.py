# controllers/definition_controller.py
"""Fetches word definitions/grammar and optional Stage 3b Qwen enrichment in BG threads."""

import os
import threading

from interfaces.definition_provider import IDefinitionProvider
from interfaces.sense_resolver import ISenseResolver
from utils.app_logger import get_logger

logger = get_logger(__name__)


class DefinitionController:
    ENV_QWEN_URL = "SUBTITLES_QWEN_URL"
    ENV_QWEN_MODEL = "SUBTITLES_QWEN_MODEL"

    def __init__(
        self,
        definition_provider: IDefinitionProvider,
        sense_resolver: ISenseResolver | None = None,
    ):
        self._definitions = definition_provider
        self._sense_resolver: ISenseResolver | None = sense_resolver
        if self._sense_resolver is None:
            qwen_url = os.environ.get(self.ENV_QWEN_URL, "").strip()
            if qwen_url:
                qwen_model = os.environ.get(self.ENV_QWEN_MODEL, "qwen").strip() or "qwen"
                self.configure_qwen_resolver(qwen_url, model=qwen_model)

    @property
    def has_sense_resolver(self) -> bool:
        return self._sense_resolver is not None

    def configure_qwen_resolver(self, base_url: str, model: str = "qwen"):
        """Configure Stage 3b contextual sense enrichment against a llama.cpp Qwen server."""
        from services.qwen_sense_service import QwenSenseService

        self._sense_resolver = QwenSenseService(base_url=base_url, model=model)

    def fetch_hover_definition(self, word, src_lang, tgt_lang, on_ready):
        """Fetch simple definition in a background thread.
        Stores result on word.simple_result, then calls on_ready(word) on the BG thread."""
        def bg():
            try:
                word.simple_result = self._definitions.fetch_definition(word.text, src_lang, tgt_lang)
                on_ready(word)
            except Exception:
                logger.exception("fetch_hover_definition failed for word=%r", word.text)
        threading.Thread(target=bg, daemon=True).start()

    def fetch_full_definition(self, word, src_lang, tgt_lang, on_ready):
        """Fetch simple + detailed definition in a background thread.
        Stores results on word, then calls on_ready(word) on the BG thread."""
        def bg():
            try:
                word.simple_result = self._definitions.fetch_definition(word.text, src_lang, tgt_lang)
                word.detail_result = self._definitions.fetch_details(word.text, src_lang, tgt_lang)
                on_ready(word)
            except Exception:
                logger.exception("fetch_full_definition failed for word=%r", word.text)
        threading.Thread(target=bg, daemon=True).start()

    def enrich_word_in_context(
        self,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        tgt_lang: str,
        on_ready,
        preceding_context: list[str] | tuple[str, ...] = (),
        following_context: list[str] | tuple[str, ...] = (),
        attested_senses: list[str] | tuple[str, ...] = (),
    ):
        """Run Stage 3b contextual sense disambiguation asynchronously.

        Calls `on_ready(enriched_dict)` on a background thread only when a valid
        enriched payload is produced. No-op if no sense resolver is configured.
        """
        resolver = self._sense_resolver
        if resolver is None:
            return

        def bg():
            try:
                result = resolver.resolve(
                    clicked_form=clicked_form,
                    source_sentence=source_sentence,
                    src_lang=src_lang,
                    tgt_lang=tgt_lang,
                    preceding_context=preceding_context,
                    following_context=following_context,
                    attested_senses=attested_senses,
                )
                if result:
                    on_ready(result)
            except Exception:
                logger.exception("Stage 3b contextual enrichment failed for %r", clicked_form)

        threading.Thread(target=bg, daemon=True).start()

    def ask_word_quick_action(
        self,
        action_id: str,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        on_ready,
        preceding_context: list[str] | tuple[str, ...] = (),
    ):
        """Run an on-demand Qwen quick action in a daemon thread.

        Calls `on_ready(action_id, answer_text)` on the background thread where
        `answer_text` is the response string or None if offline/unconfigured.
        """
        resolver = self._sense_resolver
        if resolver is None or not hasattr(resolver, "ask_quick_action"):
            def _notify_unavailable():
                try:
                    on_ready(action_id, None)
                except Exception:
                    logger.exception("ask_word_quick_action callback failed for %r", action_id)

            threading.Thread(target=_notify_unavailable, daemon=True).start()
            return

        def bg():
            answer = None
            try:
                answer = resolver.ask_quick_action(
                    action_id=action_id,
                    clicked_form=clicked_form,
                    source_sentence=source_sentence,
                    src_lang=src_lang,
                    preceding_context=preceding_context,
                )
            except Exception:
                logger.exception(
                    "ask_word_quick_action %r failed for %r", action_id, clicked_form
                )
            try:
                on_ready(action_id, answer)
            except Exception:
                logger.exception("ask_word_quick_action callback failed for %r", action_id)

        threading.Thread(target=bg, daemon=True).start()
