# controllers/app_controller.py
"""
Facade that composes the focused sub-controllers below. Views only ever
talk to AppController — it exists so views don't need to know which
sub-controller owns which feature.

    TranscriptionController  — Whisper/VAD/audio lifecycle + live sessions
    DefinitionController     — dictionary lookups (hover/click cards)
    AnkiController           — deck/note CRUD via AnkiConnect
    TranslationController    — dual-subtitle (original + English) translation
"""

import threading

from controllers.transcription_controller import TranscriptionController
from controllers.definition_controller import DefinitionController
from controllers.anki_controller import AnkiController
from controllers.translation_controller import TranslationController
from services.anki_service import AnkiService
from services.audio_device_service import AudioDeviceService
from services.definition_service import DefinitionService


class AppController:
    """Central controller — always available for definition/Anki,
    transcription loaded on demand via load_transcription()."""

    def __init__(self):
        self._transcription = TranscriptionController()
        self._definitions = DefinitionController(DefinitionService())
        self._anki = AnkiController(AnkiService())
        self._translation = TranslationController()

    # ==================================================================
    # Audio devices
    # ==================================================================

    def list_loopback_devices(self) -> list[tuple[int, str]]:
        """Return available WASAPI loopback (index, name) pairs."""
        return AudioDeviceService.list_loopback_devices()

    # ==================================================================
    # Transcription lifecycle
    # ==================================================================

    def load_transcription(self, config):
        self._transcription.load(config)

    def unload_transcription(self):
        self._transcription.unload()

    @property
    def is_transcription_loaded(self) -> bool:
        return self._transcription.is_loaded

    @property
    def is_recording(self) -> bool:
        return self._transcription.is_recording

    def set_translate(self, enabled: bool):
        """Toggle Whisper translate mode (any language → English) at runtime."""
        self._transcription.set_translate(enabled)

    def start_live_background(self, on_words_callback=None, on_partial_callback=None):
        """Live transcription with final words and live partial text."""
        self._transcription.start_background(
            on_words_callback=on_words_callback,
            on_partial_callback=on_partial_callback,
        )

    def stop_live_background(self, save_wav=True):
        return self._transcription.stop_background(save_wav=save_wav)

    def extract_audio_clip(
        self,
        start_sec: float,
        end_sec: float,
        pad_sec: float = 0.15,
    ) -> bytes | None:
        """Extract an in-memory WAV clip from the live 16 kHz mono ring buffer."""
        return self._transcription.extract_audio_clip(start_sec, end_sec, pad_sec=pad_sec)

    # ==================================================================
    # Dual subtitle (original + English translation)
    # ==================================================================

    @property
    def is_dual_subtitle_enabled(self) -> bool:
        return self._translation.is_enabled

    def set_dual_subtitle(self, enabled: bool):
        """Toggle dual-subtitle mode (show original + English translation)."""
        self._translation.set_enabled(enabled)

    def configure_qwen_translation(self, base_url: str, model: str = "qwen"):
        """Configure self-hosted Qwen (llama.cpp) endpoint for Path 2 + Stage 3b."""
        self._translation.configure_qwen(base_url, model=model)
        self._definitions.configure_qwen_resolver(base_url, model=model)

    def test_qwen_connection(self, base_url: str, on_ready):
        """Probe a llama.cpp Qwen server in a background thread; calls on_ready(ok: bool)."""
        def bg():
            from services.qwen_sense_service import QwenSenseService

            svc = QwenSenseService(base_url=base_url)
            try:
                ok = svc.health_check()
            finally:
                svc.close()
            on_ready(ok)

        threading.Thread(target=bg, daemon=True).start()

    def reset_context_session(self):
        """Reset the rolling dialogue context buffer for a new session."""
        self._translation.reset_session()

    def record_committed_caption(
        self,
        text: str,
        words: list | None = None,
        restarted: bool = True,
    ) -> tuple[int, int]:
        """Record or revise the active committed caption; returns (sentence_id, revision)."""
        sentence = self._translation.record_committed_caption(
            text=text,
            words=words,
            restarted=restarted,
        )
        return sentence.sentence_id, sentence.revision

    def translate_committed_sentence(
        self,
        sentence_id: int,
        revision: int,
        source_lang: str,
        callback,
    ):
        """Translate sentence_id using rolling context; callback(sid, rev, translated)."""
        self._translation.translate_sentence(sentence_id, revision, source_lang, callback)

    def accept_sentence_translation(
        self,
        sentence_id: int,
        revision: int,
        translated: str,
    ) -> bool:
        """Persist translation in the rolling context buffer if revision still matches."""
        return self._translation.accept_translation(sentence_id, revision, translated)

    def get_sentence_context(self, sentence_id: int) -> tuple[list[str], list[str]]:
        """Return (preceding_sentences, following_sentences) for sentence_id."""
        return self._translation.get_context_window(sentence_id)

    def translate_subtitle(self, text: str, source_lang: str, callback):
        """Translate subtitle text asynchronously.
        callback(translated_text) called on a BG thread."""
        self._translation.translate(text, source_lang, callback)

    # ==================================================================
    # Definition methods  (always available, no model needed)
    # ==================================================================

    def fetch_hover_definition(self, word, src_lang, tgt_lang, on_ready):
        self._definitions.fetch_hover_definition(word, src_lang, tgt_lang, on_ready)

    def fetch_full_definition(self, word, src_lang, tgt_lang, on_ready):
        self._definitions.fetch_full_definition(word, src_lang, tgt_lang, on_ready)

    @property
    def has_contextual_enrichment(self) -> bool:
        return self._definitions.has_sense_resolver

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
        self._definitions.enrich_word_in_context(
            clicked_form=clicked_form,
            source_sentence=source_sentence,
            src_lang=src_lang,
            tgt_lang=tgt_lang,
            on_ready=on_ready,
            preceding_context=preceding_context,
            following_context=following_context,
            attested_senses=attested_senses,
        )

    def ask_word_quick_action(
        self,
        action_id: str,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        on_ready,
        preceding_context: list[str] | tuple[str, ...] = (),
    ):
        self._definitions.ask_word_quick_action(
            action_id=action_id,
            clicked_form=clicked_form,
            source_sentence=source_sentence,
            src_lang=src_lang,
            on_ready=on_ready,
            preceding_context=preceding_context,
        )

    # ==================================================================
    # Anki methods  (always available, no model needed)
    # ==================================================================

    def ensure_anki_ready(self, on_ready):
        self._anki.ensure_anki_ready(on_ready)

    def create_anki_deck(self, name, on_ready):
        self._anki.create_anki_deck(name, on_ready)

    def get_anki_model_names(self, on_ready=None) -> list[str]:
        if on_ready is not None:
            self._anki.get_model_names(on_ready)
            return []
        return self._await_anki(self._anki.get_model_names)

    def get_anki_model_field_names(self, model_name: str, on_ready=None) -> list[str]:
        if on_ready is not None:
            self._anki.get_model_field_names(model_name, on_ready)
            return []
        return self._await_anki(self._anki.get_model_field_names, model_name)

    def verify_br_model(self, note_type: str, on_ready=None) -> dict:
        if on_ready is not None:
            self._anki.verify_br_model(note_type, on_ready)
            return {}
        return self._await_anki(self._anki.verify_br_model, note_type)

    def verify_br_decks(self, on_ready=None) -> dict:
        if on_ready is not None:
            self._anki.verify_br_decks(on_ready)
            return {}
        return self._await_anki(self._anki.verify_br_decks)

    def store_anki_media(self, filename: str, data: bytes, on_ready=None) -> dict:
        if on_ready is not None:
            self._anki.store_media_file(filename, data, on_ready)
            return {}
        return self._await_anki(self._anki.store_media_file, filename, data)

    def find_anki_duplicates(
        self,
        note_type: str,
        primary_field: str,
        value: str,
        on_ready=None,
    ) -> list[int]:
        if on_ready is not None:
            self._anki.find_duplicates(note_type, primary_field, value, on_ready)
            return []
        return self._await_anki(
            self._anki.find_duplicates, note_type, primary_field, value,
        )

    def add_br_note(
        self,
        deck_name: str,
        note_type: str,
        fields: dict[str, str],
        tags: list[str] | None = None,
        allow_duplicate: bool = False,
        on_ready=None,
    ) -> dict:
        if on_ready is not None:
            self._anki.add_br_note(
                deck_name,
                note_type,
                fields,
                on_ready,
                tags=tags,
                allow_duplicate=allow_duplicate,
            )
            return {}
        return self._await_anki(
            self._anki.add_br_note,
            deck_name,
            note_type,
            fields,
            tags=tags,
            allow_duplicate=allow_duplicate,
        )

    def save_to_anki(self, word, deck_name, src_lang, on_ready):
        self._anki.save_to_anki(word, deck_name, src_lang, on_ready)

    @staticmethod
    def _await_anki(fn, *args, **kwargs):
        done = threading.Event()
        box: list = []

        def _capture(value):
            box.append(value)
            done.set()

        fn(*args, _capture, **kwargs)
        done.wait()
        return box[0]
