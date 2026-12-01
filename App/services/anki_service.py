"""
AnkiConnect integration — adds flashcards to a running Anki instance.

Requires Anki with the AnkiConnect plugin (localhost:8765).
Auto-launches Anki if not already running.
"""

import base64
import os
import glob
import subprocess
import time
import requests

from interfaces.anki_gateway import IAnkiGateway
from models.br_anki_schema import (
    BR_DECKS,
    BR_NOTE_FIELDS,
    BR_PRIMARY_FIELD,
    validate_br_note_fields,
    validate_br_tags,
)
from services.anki_note_template import AnkiNoteTemplate
from utils.app_logger import get_logger

logger = get_logger(__name__)

ANKI_URL = "http://localhost:8765"
ANKI_VERSION = 6

_ANKI_SEARCH_DIRS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Anki"),
    r"C:\Program Files\Anki",
    r"C:\Program Files (x86)\Anki",
]


def _invoke(action: str, **params) -> dict:
    payload = {"action": action, "version": ANKI_VERSION}
    if params:
        payload["params"] = params
    r = requests.post(ANKI_URL, json=payload, timeout=4)
    r.raise_for_status()
    body = r.json()
    if body.get("error"):
        raise Exception(body["error"])
    return body


def is_anki_available() -> bool:
    try:
        _invoke("version")
        return True
    except Exception:
        return False


def _find_anki_exe() -> str | None:
    for directory in _ANKI_SEARCH_DIRS:
        pattern = os.path.join(directory, "anki.exe")
        matches = glob.glob(pattern)
        if matches:
            return matches[0]
    return None


def ensure_anki_running(timeout: float = 15.0) -> bool:
    """Launch Anki if not running. Wait up to `timeout` seconds for AnkiConnect.
    Returns True if AnkiConnect is reachable afterwards."""
    if is_anki_available():
        return True

    exe = _find_anki_exe()
    if not exe:
        return False

    subprocess.Popen([exe], creationflags=subprocess.DETACHED_PROCESS)

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_anki_available():
            return True
        time.sleep(1.0)

    return False


def get_deck_names() -> list[str]:
    body = _invoke("deckNames")
    return body.get("result", [])


def create_deck(deck_name: str) -> dict:
    try:
        _invoke("createDeck", deck=deck_name)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_model_names() -> list[str]:
    body = _invoke("modelNames")
    return body.get("result", [])


def get_model_field_names(model_name: str) -> list[str]:
    body = _invoke("modelFieldNames", modelName=model_name)
    return body.get("result", [])


def verify_br_model(note_type: str) -> dict:
    """Verify via AnkiConnect that note_type exists and its fields match Appendix A."""
    if note_type not in BR_NOTE_FIELDS:
        return {
            "ok": False,
            "missing_model": True,
            "missing_fields": [],
            "extra_fields": [],
            "error": f"Unknown BR note type: {note_type!r}",
        }

    expected = list(BR_NOTE_FIELDS[note_type])
    try:
        model_names = get_model_names()
    except Exception as e:
        logger.exception("verify_br_model failed querying modelNames for %r", note_type)
        return {
            "ok": False,
            "missing_model": False,
            "missing_fields": [],
            "extra_fields": [],
            "error": str(e),
        }

    if note_type not in model_names:
        return {
            "ok": False,
            "missing_model": True,
            "missing_fields": expected,
            "extra_fields": [],
            "error": f"Note type {note_type!r} is missing from Anki.",
        }

    try:
        actual = get_model_field_names(note_type)
    except Exception as e:
        logger.exception("verify_br_model failed querying modelFieldNames for %r", note_type)
        return {
            "ok": False,
            "missing_model": False,
            "missing_fields": [],
            "extra_fields": [],
            "error": str(e),
        }

    missing_fields = [f for f in expected if f not in actual]
    extra_fields = [f for f in actual if f not in expected]
    ok = not missing_fields and not extra_fields
    error = None
    if not ok:
        parts = []
        if missing_fields:
            parts.append(f"missing fields: {', '.join(missing_fields)}")
        if extra_fields:
            parts.append(f"extra fields: {', '.join(extra_fields)}")
        error = f"Note type {note_type!r} schema mismatch ({'; '.join(parts)})."

    return {
        "ok": ok,
        "missing_model": False,
        "missing_fields": missing_fields,
        "extra_fields": extra_fields,
        "error": error,
    }


def _escape_anki_query(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def find_duplicates(note_type: str, primary_field: str, value: str) -> list[int]:
    """Return matching Anki note IDs for (note_type, primary_field, value)."""
    cleaned = value.strip() if isinstance(value, str) else ""
    if not cleaned:
        return []
    query = (
        f'note:"{_escape_anki_query(note_type)}" '
        f'{_escape_anki_query(primary_field)}:"{_escape_anki_query(cleaned)}"'
    )
    body = _invoke("findNotes", query=query)
    return body.get("result", [])


def verify_br_decks() -> dict:
    """Verify which of the 10 permanent BR Portuguese::* decks exist in Anki."""
    try:
        live_decks = set(get_deck_names())
    except Exception as e:
        return {"ok": False, "present": [], "missing": list(BR_DECKS), "error": str(e)}
    present = [d for d in BR_DECKS if d in live_decks]
    missing = [d for d in BR_DECKS if d not in live_decks]
    return {"ok": len(missing) == 0, "present": present, "missing": missing, "error": None}


def store_media_file(filename: str, data: bytes) -> dict:
    """Upload raw audio/media bytes to Anki's collection.media via AnkiConnect."""
    if not filename or not data:
        return {"success": False, "error": "Filename and media bytes are required."}
    try:
        encoded = base64.b64encode(data).decode("ascii")
        body = _invoke("storeMediaFile", filename=filename, data=encoded)
        return {"success": True, "filename": body.get("result") or filename}
    except Exception as e:
        logger.exception("store_media_file failed for filename=%r", filename)
        return {"success": False, "error": str(e)}


def add_br_note(
    deck_name: str,
    note_type: str,
    fields: dict[str, str],
    tags: list[str] | None = None,
    allow_duplicate: bool = False,
) -> dict:
    """Validate and export a BR::* note via AnkiConnect without mutating models.

    Performs an export-time duplicate check on the primary field unless
    `allow_duplicate=True` is explicitly confirmed by the user.
    """
    field_errors = validate_br_note_fields(note_type, fields)
    if field_errors:
        return {"success": False, "error": "; ".join(field_errors)}

    primary_field = BR_PRIMARY_FIELD[note_type]
    primary_value = fields.get(primary_field, "").strip()
    if not primary_value:
        return {
            "success": False,
            "error": f"Primary field {primary_field!r} for {note_type!r} cannot be empty.",
        }

    clean_tags: list[str] = []
    if tags:
        valid_tags, rejected_tags = validate_br_tags(tags)
        if rejected_tags:
            return {
                "success": False,
                "error": f"Invalid BR tag(s): {', '.join(rejected_tags)}",
                "rejected_tags": rejected_tags,
            }
        clean_tags = valid_tags

    verification = verify_br_model(note_type)
    if not verification["ok"]:
        return {
            "success": False,
            "error": verification["error"],
            "verification": verification,
        }

    if not allow_duplicate:
        try:
            dup_ids = find_duplicates(note_type, primary_field, primary_value)
        except Exception:
            dup_ids = []
        if dup_ids:
            return {
                "success": False,
                "duplicate_ids": dup_ids,
                "error": (
                    f"Duplicate {note_type} note already exists for "
                    f"{primary_field}={primary_value!r} ({len(dup_ids)} match(es))."
                ),
            }

    payload_fields = {name: fields.get(name, "") for name in BR_NOTE_FIELDS[note_type]}
    try:
        body = _invoke(
            "addNote",
            note={
                "deckName": deck_name,
                "modelName": note_type,
                "fields": payload_fields,
                "tags": clean_tags,
                "options": {
                    "allowDuplicate": bool(allow_duplicate),
                    "duplicateScope": "deck",
                },
            },
        )
        return {"success": True, "note_id": body.get("result")}
    except Exception as e:
        logger.exception("add_br_note failed for deck=%r note_type=%r", deck_name, note_type)
        return {"success": False, "error": str(e)}


_model_checked = False


def ensure_model_exists():
    """Create the custom note type if it doesn't already exist (cached after first check)."""
    global _model_checked
    if _model_checked:
        return
    body = _invoke("modelNames")
    if AnkiNoteTemplate.MODEL_NAME in body.get("result", []):
        _model_checked = True
        return
    _invoke(
        "createModel",
        modelName=AnkiNoteTemplate.MODEL_NAME,
        inOrderFields=AnkiNoteTemplate.FIELDS,
        css=AnkiNoteTemplate.CSS,
        cardTemplates=[{
            "Name": "Card 1",
            "Front": AnkiNoteTemplate.FRONT,
            "Back": AnkiNoteTemplate.BACK,
        }],
    )
    _model_checked = True


def add_note(deck_name: str, fields: dict) -> dict:
    try:
        ensure_model_exists()
        _invoke(
            "addNote",
            note={
                "deckName": deck_name,
                "modelName": AnkiNoteTemplate.MODEL_NAME,
                "fields": fields,
                "options": {
                    "allowDuplicate": False,
                    "duplicateScope": "deck",
                },
            },
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def build_note_fields(
    word_text: str,
    simple_result: dict,
    detail_result: dict,
    src_lang: str,
) -> dict:
    """Build the field dict for a 'Subtitles to Anki' note from API results."""
    from services.definition_service import (
        SKIP_TAGS, pick_pronunciations, pick_forms, is_inflection_definition,
    )

    d = detail_result.get("details", {})

    # Meaning
    meaning_parts = []
    simple_def = simple_result.get("definition", "")
    if simple_def and simple_def != "No definition found.":
        meaning_parts.append(simple_def)

    senses = d.get("senses", [])
    if senses:
        filtered = [s for s in senses if not (set(s.get("tags", [])) & SKIP_TAGS)]
        real = [s for s in filtered if not is_inflection_definition(s.get("definition", ""))]
        infl = [s for s in filtered if is_inflection_definition(s.get("definition", ""))]
        for s in (real or infl)[:3]:
            defi = s.get("definition", "")
            if defi and defi != simple_def:
                meaning_parts.append(defi)

    # Grammar
    grammar_parts = []
    pos = d.get("partOfSpeech", simple_result.get("grammar", ""))
    if pos:
        grammar_parts.append(pos)
    prons = pick_pronunciations(d.get("pronunciations", []), src_lang)
    if prons:
        pron_text = prons[0].get("text", "")
        if pron_text:
            grammar_parts.append(pron_text)
    forms = pick_forms(d.get("forms", []))
    if forms:
        form_strs = []
        for f in forms[:4]:
            w = f.get("word", "")
            tags = f.get("tags", [])
            tag_str = f" ({', '.join(tags)})" if tags else ""
            form_strs.append(f"{w}{tag_str}")
        grammar_parts.append("Forms: " + ", ".join(form_strs))

    # Example
    example = ""
    if senses:
        for s in senses:
            examples = s.get("examples", [])
            if examples:
                example = examples[0]
                break

    return {
        "Word": word_text,
        "Meaning": " | ".join(meaning_parts) if meaning_parts else "",
        "Grammar": " · ".join(grammar_parts) if grammar_parts else "",
        "Example": example,
        "Example Translation": "",
        "Register": pos if pos else "",
    }


class AnkiService(IAnkiGateway):
    """Thin OOP facade over the AnkiConnect functions above."""

    # ── connection lifecycle ──────────────────────────────────────────
    def is_available(self) -> bool:
        return is_anki_available()

    def ensure_running(self, timeout: float = 15.0) -> bool:
        return ensure_anki_running(timeout)

    # ── deck CRUD ──────────────────────────────────────────────────────
    def get_deck_names(self) -> list[str]:
        return get_deck_names()

    def create_deck(self, deck_name: str) -> dict:
        return create_deck(deck_name)

    # ── model inspection & verification ───────────────────────────────
    def get_model_names(self) -> list[str]:
        return get_model_names()

    def get_model_field_names(self, model_name: str) -> list[str]:
        return get_model_field_names(model_name)

    def verify_br_model(self, note_type: str) -> dict:
        return verify_br_model(note_type)

    def verify_br_decks(self) -> dict:
        return verify_br_decks()

    # ── media & note CRUD ────────────────────────────────────────────
    def store_media_file(self, filename: str, data: bytes) -> dict:
        return store_media_file(filename, data)

    def find_duplicates(self, note_type: str, primary_field: str, value: str) -> list[int]:
        return find_duplicates(note_type, primary_field, value)

    def add_br_note(
        self,
        deck_name: str,
        note_type: str,
        fields: dict[str, str],
        tags: list[str] | None = None,
        allow_duplicate: bool = False,
    ) -> dict:
        return add_br_note(
            deck_name,
            note_type,
            fields,
            tags=tags,
            allow_duplicate=allow_duplicate,
        )

    def add_note(self, deck_name: str, fields: dict) -> dict:
        return add_note(deck_name, fields)
