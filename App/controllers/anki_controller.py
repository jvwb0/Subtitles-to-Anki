# controllers/anki_controller.py
"""Anki deck/note CRUD, run in background threads for the GUI."""

import threading

from interfaces.anki_gateway import IAnkiGateway
from services.anki_service import build_note_fields
from utils.app_logger import get_logger

logger = get_logger(__name__)


class AnkiController:
    def __init__(self, anki_gateway: IAnkiGateway):
        self._anki = anki_gateway

    def ensure_anki_ready(self, on_ready):
        """Launch Anki + fetch deck list in a background thread.
        Calls on_ready(ok: bool, decks: list) on the BG thread."""
        def bg():
            try:
                ok = self._anki.ensure_running(timeout=15.0)
                decks = []
                if ok:
                    try:
                        decks = self._anki.get_deck_names()
                    except Exception:
                        logger.exception("get_deck_names failed")
                on_ready(ok, decks)
            except Exception:
                logger.exception("ensure_anki_ready failed")
                on_ready(False, [])
        threading.Thread(target=bg, daemon=True).start()

    # ── deck CRUD ──────────────────────────────────────────────────────
    def create_anki_deck(self, name, on_ready):
        """Create a new Anki deck in a background thread.
        Calls on_ready(result: dict) on the BG thread."""
        def bg():
            try:
                on_ready(self._anki.create_deck(name))
            except Exception as e:
                logger.exception("create_anki_deck failed for name=%r", name)
                on_ready({"success": False, "error": str(e)})
        threading.Thread(target=bg, daemon=True).start()

    # ── model inspection & verification ───────────────────────────────
    def get_model_names(self, on_ready):
        """Fetch Anki note-type names in a background thread.
        Calls on_ready(models: list[str]) on the BG thread."""
        def bg():
            try:
                on_ready(self._anki.get_model_names())
            except Exception:
                logger.exception("get_model_names failed")
                on_ready([])
        threading.Thread(target=bg, daemon=True).start()

    def get_model_field_names(self, model_name: str, on_ready):
        """Fetch field names for model_name in a background thread.
        Calls on_ready(fields: list[str]) on the BG thread."""
        def bg():
            try:
                on_ready(self._anki.get_model_field_names(model_name))
            except Exception:
                logger.exception("get_model_field_names failed for model=%r", model_name)
                on_ready([])
        threading.Thread(target=bg, daemon=True).start()

    def verify_br_model(self, note_type: str, on_ready):
        """Verify a BR::* note type against Appendix A in a background thread.
        Calls on_ready(result: dict) on the BG thread."""
        def bg():
            try:
                on_ready(self._anki.verify_br_model(note_type))
            except Exception as e:
                logger.exception("verify_br_model failed for note_type=%r", note_type)
                on_ready({
                    "ok": False,
                    "missing_model": False,
                    "missing_fields": [],
                    "extra_fields": [],
                    "error": str(e),
                })
        threading.Thread(target=bg, daemon=True).start()

    def verify_br_decks(self, on_ready):
        """Verify the 10 permanent BR Portuguese::* decks in a background thread."""
        def bg():
            try:
                on_ready(self._anki.verify_br_decks())
            except Exception as e:
                logger.exception("verify_br_decks failed")
                on_ready({"ok": False, "present": [], "missing": [], "error": str(e)})
        threading.Thread(target=bg, daemon=True).start()

    # ── media & note CRUD ────────────────────────────────────────────
    def store_media_file(self, filename: str, data: bytes, on_ready):
        """Upload raw audio bytes to Anki collection.media in a background thread."""
        def bg():
            try:
                on_ready(self._anki.store_media_file(filename, data))
            except Exception as e:
                logger.exception("store_media_file failed for filename=%r", filename)
                on_ready({"success": False, "error": str(e)})
        threading.Thread(target=bg, daemon=True).start()

    def find_duplicates(self, note_type: str, primary_field: str, value: str, on_ready):
        """Query AnkiConnect for duplicate notes in a background thread.
        Calls on_ready(note_ids: list[int]) on the BG thread."""
        def bg():
            try:
                on_ready(self._anki.find_duplicates(note_type, primary_field, value))
            except Exception:
                logger.exception(
                    "find_duplicates failed for note_type=%r field=%r",
                    note_type,
                    primary_field,
                )
                on_ready([])
        threading.Thread(target=bg, daemon=True).start()

    def add_br_note(
        self,
        deck_name: str,
        note_type: str,
        fields: dict[str, str],
        on_ready,
        tags: list[str] | None = None,
        allow_duplicate: bool = False,
    ):
        """Validate and add a BR::* note in a background thread.
        Calls on_ready(result: dict) on the BG thread."""
        def bg():
            try:
                on_ready(
                    self._anki.add_br_note(
                        deck_name,
                        note_type,
                        fields,
                        tags=tags,
                        allow_duplicate=allow_duplicate,
                    )
                )
            except Exception as e:
                logger.exception(
                    "add_br_note failed for deck=%r note_type=%r",
                    deck_name,
                    note_type,
                )
                on_ready({"success": False, "error": str(e)})
        threading.Thread(target=bg, daemon=True).start()

    def save_to_anki(self, word, deck_name, src_lang, on_ready):
        """Build note fields and save to Anki in a background thread.
        Calls on_ready(result: dict) on the BG thread."""
        def bg():
            try:
                fields = build_note_fields(
                    word.text, word.simple_result or {}, word.detail_result or {}, src_lang,
                )
                on_ready(self._anki.add_note(deck_name, fields))
            except Exception as e:
                logger.exception("save_to_anki failed for word=%r", word.text)
                on_ready({"success": False, "error": str(e)})
        threading.Thread(target=bg, daemon=True).start()
