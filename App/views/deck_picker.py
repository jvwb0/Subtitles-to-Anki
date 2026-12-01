# views/deck_picker.py
"""Editable BR::* Anki card preview and export dialog."""

import re
import threading
import time

try:
    import winsound
except ImportError:  # pragma: no cover - non-Windows fallback
    winsound = None

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from models.br_anki_schema import (
    BR_NOTE_FIELDS,
    BR_NOTE_TYPES,
    BR_PRIMARY_FIELD,
    build_br_fields,
    recommend_note_type_and_deck,
    validate_br_tags,
    validate_production_cue,
)
from utils.app_logger import get_logger
from views.theme import Theme

logger = get_logger(__name__)

_BG_DARK = "#17191d"
_CARD_DARK = "#202329"
_SURFACE_DARK = "#25282f"
_SURFACE_HOVER_DARK = "#30343d"
_BORDER_DARK = "#343840"
_FG_DARK = "#f4f6f8"
_MUTED_DARK = "#a9afb8"
_MINT = "#64d8b5"
_MINT_HOVER = "#7ee3c5"
_AMBER = "#f0b429"
_RED = "#e5484d"

_MULTILINE_FIELDS: frozenset[str] = frozenset({
    "meaning_en",
    "production_cue",
    "prompt",
    "lexical_pattern",
    "morphology",
    "literal_meaning",
    "culture_context",
    "example_pt",
    "example_en",
    "usage_note",
    "decision_rule",
    "contrast_note",
    "morphology_rule",
    "irregularity_note",
    "rule",
    "why",
    "spoken_usage",
    "transcript_pt",
    "listening_cue",
    "reduction_note",
    "context",
    "why_it_matters",
    "language_link",
})

_NON_SLUG_RE = re.compile(r"[^a-z0-9]+")
_NON_WORD_RE = re.compile(r"[^\w\s]")


class DeckPickerDialog(QDialog):
    """Editable BR::* Anki card preview, schema verifier, and export dialog."""

    saved = Signal()

    # Background-thread controller results marshal to the GUI thread via signals.
    _decks_loaded = Signal(bool, list)
    _check_finished = Signal(int, dict, list)
    _save_finished = Signal(dict)

    def __init__(
        self,
        controller,
        word_obj,
        src_lang: str,
        parent=None,
        linguistic_data: dict | None = None,
    ):
        super().__init__(parent)
        self._controller = controller
        self._word = word_obj
        self._src_lang = src_lang
        self._linguistic_data = linguistic_data if isinstance(linguistic_data, dict) else {}

        self._closed = False
        self._anki_connected = False
        self._schema_ok = False
        self._fallback_mode = False
        self._tags_valid = True
        self._saving = False
        self._check_seq = 0
        self._field_widgets: dict[str, QLineEdit | QPlainTextEdit] = {}
        self._sentence_clip: bytes | None = None
        self._word_clip: bytes | None = None
        self._audio_checkbox: QCheckBox | None = None
        self._audio_scope_combo: QComboBox | None = None
        self._audio_play_btn: QPushButton | None = None

        self._merged_data = self._merge_linguistic_data(word_obj, self._linguistic_data)
        self._recommended_type, self._recommended_deck, self._rationale = (
            self._compute_recommendation()
        )
        self._extract_scene_clips()
        self._source_sentence = _clean_str(self._merged_data.get("source_sentence"))
        self._source_translation = _clean_str(self._merged_data.get("source_translation"))

        self._dup_timer = QTimer(self)
        self._dup_timer.setSingleShot(True)
        self._dup_timer.setInterval(350)
        self._dup_timer.timeout.connect(self._schedule_schema_and_dup_check)

        self._decks_loaded.connect(self._on_decks_loaded)
        self._check_finished.connect(self._on_check_finished)
        self._save_finished.connect(self._apply_save_result)

        self.setWindowTitle("Export BR Card to Anki")
        self.setMinimumSize(460, 520)
        self.resize(500, 640)
        self.setStyleSheet(self._build_stylesheet())

        self._build_ui()
        self._rebuild_field_inputs(self._recommended_type)
        self._on_tags_changed()
        self._load_anki_decks()

    # ── public getters ────────────────────────────────────────────────
    def current_note_type(self) -> str:
        return self._note_type_combo.currentText().strip()

    def current_deck(self) -> str:
        return self._deck_combo.currentText().strip()

    def collect_fields(self) -> dict[str, str]:
        note_type = self.current_note_type()
        expected = BR_NOTE_FIELDS.get(note_type, ())
        return {name: self._get_field_value(name) for name in expected}

    def collect_tags(self) -> tuple[list[str], list[str]]:
        raw = [t for t in re.split(r"[\s,]+", self._tags_edit.text().strip()) if t]
        return validate_br_tags(raw)

    def done(self, result: int) -> None:
        self._closed = True
        self._dup_timer.stop()
        super().done(result)

    # ── UI construction ───────────────────────────────────────────────
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        # (a) Header
        header_row = QHBoxLayout()
        header_row.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self._title_lbl = QLabel(self._header_title())
        self._title_lbl.setObjectName("dialogTitle")
        self._title_lbl.setWordWrap(True)
        title_col.addWidget(self._title_lbl)

        self._conn_lbl = QLabel("Connecting to Anki…")
        self._conn_lbl.setObjectName("connStatus")
        title_col.addWidget(self._conn_lbl)
        header_row.addLayout(title_col, 1)
        root.addLayout(header_row)

        # (b) Recommendation & Selectors
        selector_card = QFrame()
        selector_card.setObjectName("selectorCard")
        sel_layout = QVBoxLayout(selector_card)
        sel_layout.setContentsMargins(12, 10, 12, 10)
        sel_layout.setSpacing(6)

        sel_form = QFormLayout()
        sel_form.setContentsMargins(0, 0, 0, 0)
        sel_form.setHorizontalSpacing(10)
        sel_form.setVerticalSpacing(6)

        self._note_type_combo = QComboBox()
        self._note_type_combo.addItems(list(BR_NOTE_TYPES))
        idx = self._note_type_combo.findText(self._recommended_type)
        if idx >= 0:
            self._note_type_combo.setCurrentIndex(idx)
        self._note_type_combo.currentTextChanged.connect(self._on_note_type_changed)
        sel_form.addRow(self._field_caption("Note type"), self._note_type_combo)

        self._deck_combo = QComboBox()
        self._deck_combo.setEnabled(False)
        self._deck_combo.addItem("Loading decks…")
        self._deck_combo.currentTextChanged.connect(self._update_save_enabled)
        sel_form.addRow(self._field_caption("Deck"), self._deck_combo)
        sel_layout.addLayout(sel_form)

        self._rationale_lbl = QLabel(self._rationale)
        self._rationale_lbl.setObjectName("mutedHint")
        self._rationale_lbl.setWordWrap(True)
        sel_layout.addWidget(self._rationale_lbl)
        root.addWidget(selector_card)

        # (c) Live Schema & Duplicate Banners
        self._schema_banner = QLabel("")
        self._schema_banner.setObjectName("errorBanner")
        self._schema_banner.setWordWrap(True)
        self._schema_banner.hide()
        root.addWidget(self._schema_banner)

        self._dup_banner = QLabel("")
        self._dup_banner.setObjectName("warnBanner")
        self._dup_banner.setWordWrap(True)
        self._dup_banner.hide()
        root.addWidget(self._dup_banner)

        # (d) Reference-only source quote (if present) + Editable Fields Scroll Area
        if self._source_sentence:
            quote_card = QFrame()
            quote_card.setObjectName("quoteCard")
            quote_layout = QVBoxLayout(quote_card)
            quote_layout.setContentsMargins(10, 8, 10, 8)
            quote_layout.setSpacing(2)

            quote_heading = QLabel("Source quote (reference only)")
            quote_heading.setObjectName("quoteHeading")
            quote_layout.addWidget(quote_heading)

            quote_text = QLabel(self._source_sentence)
            quote_text.setObjectName("quoteText")
            quote_text.setWordWrap(True)
            quote_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            quote_layout.addWidget(quote_text)

            if self._source_translation:
                quote_trans = QLabel(self._source_translation)
                quote_trans.setObjectName("mutedHint")
                quote_trans.setWordWrap(True)
                quote_layout.addWidget(quote_trans)

            root.addWidget(quote_card)

        # (d2) Optional Scene Audio clip preview & Word/Sentence toggle
        if self._sentence_clip or self._word_clip:
            audio_row = QHBoxLayout()
            audio_row.setSpacing(8)
            self._audio_checkbox = QCheckBox("Attach scene audio (±150ms)")
            self._audio_checkbox.setChecked(True)
            audio_row.addWidget(self._audio_checkbox)

            self._audio_scope_combo = QComboBox()
            if self._sentence_clip:
                self._audio_scope_combo.addItem("Sentence clip", "sentence")
            if self._word_clip:
                self._audio_scope_combo.addItem("Word clip", "word")
            audio_row.addWidget(self._audio_scope_combo)

            self._audio_play_btn = QPushButton("▶ Play")
            self._audio_play_btn.setFixedWidth(74)
            self._audio_play_btn.clicked.connect(self._on_play_audio)
            audio_row.addWidget(self._audio_play_btn)
            audio_row.addStretch(1)
            root.addLayout(audio_row)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("fieldsScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._fields_container = QWidget()
        self._fields_container.setObjectName("fieldsContainer")
        self._fields_form = QFormLayout(self._fields_container)
        self._fields_form.setContentsMargins(4, 4, 8, 4)
        self._fields_form.setHorizontalSpacing(10)
        self._fields_form.setVerticalSpacing(7)
        self._fields_form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow
        )
        self._scroll.setWidget(self._fields_container)
        root.addWidget(self._scroll, 1)

        # (e) Tags input
        tags_box = QVBoxLayout()
        tags_box.setSpacing(3)
        tags_row = QHBoxLayout()
        tags_row.setSpacing(8)
        tags_row.addWidget(self._field_caption("Tags"))

        self._tags_edit = QLineEdit()
        self._tags_edit.setPlaceholderText("e.g. pos::verb register::informal region::bahia")
        initial_tags = self._build_initial_tags()
        if initial_tags:
            self._tags_edit.setText(" ".join(initial_tags))
        self._tags_edit.textChanged.connect(self._on_tags_changed)
        tags_row.addWidget(self._tags_edit, 1)
        tags_box.addLayout(tags_row)

        self._tags_feedback = QLabel("")
        self._tags_feedback.setObjectName("mutedHint")
        self._tags_feedback.setWordWrap(True)
        tags_box.addWidget(self._tags_feedback)
        root.addLayout(tags_box)

        # (f) Footer
        self._status_lbl = QLabel("")
        self._status_lbl.setObjectName("footerStatus")
        self._status_lbl.setWordWrap(True)
        self._status_lbl.hide()
        root.addWidget(self._status_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        btn_row.addStretch(1)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self._cancel_btn)

        self._save_btn = QPushButton("Save to Anki")
        self._save_btn.setObjectName("mintPrimaryBtn")
        self._save_btn.setEnabled(False)
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)
        root.addLayout(btn_row)

    def _rebuild_field_inputs(self, note_type: str) -> None:
        while self._fields_form.rowCount() > 0:
            self._fields_form.removeRow(0)
        self._field_widgets.clear()

        populated = build_br_fields(note_type, self._merged_data)
        primary_field = BR_PRIMARY_FIELD.get(note_type, "")

        for field_name in BR_NOTE_FIELDS.get(note_type, ()):
            value = populated.get(field_name, "")
            is_primary = field_name == primary_field
            caption = f"{field_name} *" if is_primary else field_name
            lbl = self._field_caption(caption, accent=is_primary)

            if field_name in _MULTILINE_FIELDS:
                editor: QLineEdit | QPlainTextEdit = QPlainTextEdit()
                editor.setPlainText(value)
                editor.setTabChangesFocus(True)
                editor.setFixedHeight(52)
                if is_primary:
                    editor.textChanged.connect(self._on_primary_field_edited)
            else:
                editor = QLineEdit()
                editor.setText(value)
                if is_primary:
                    editor.textChanged.connect(self._on_primary_field_edited)

            self._field_widgets[field_name] = editor
            self._fields_form.addRow(lbl, editor)

        self._update_save_enabled()

    # ── background Anki operations ────────────────────────────────────
    def _load_anki_decks(self) -> None:
        def _emit_ready(ok: bool, decks: list) -> None:
            if not self._closed:
                self._decks_loaded.emit(bool(ok), list(decks or []))

        if hasattr(self._controller, "ensure_anki_ready"):
            try:
                self._controller.ensure_anki_ready(on_ready=_emit_ready)
                return
            except Exception:
                logger.exception("ensure_anki_ready invocation failed")
                _emit_ready(False, [])
                return

        def bg() -> None:
            try:
                decks = self._controller.get_anki_decks()
                _emit_ready(True, decks)
            except Exception:
                logger.exception("get_anki_decks failed")
                _emit_ready(False, [])

        threading.Thread(target=bg, daemon=True).start()

    def _schedule_schema_and_dup_check(self) -> None:
        if self._closed or not self._anki_connected:
            return

        note_type = self.current_note_type()
        if note_type not in BR_NOTE_FIELDS:
            return

        self._check_seq += 1
        seq = self._check_seq
        primary_field = BR_PRIMARY_FIELD[note_type]
        primary_value = self._get_field_value(primary_field)

        self._schema_ok = False
        self._update_save_enabled()

        def bg() -> None:
            verification: dict = {
                "ok": False,
                "missing_model": False,
                "missing_fields": [],
                "extra_fields": [],
                "error": "Verification failed.",
            }
            dup_ids: list[int] = []
            try:
                verification = self._controller.verify_br_model(note_type)
            except Exception as exc:
                logger.exception("verify_br_model failed for %r", note_type)
                verification["error"] = str(exc)

            if primary_value and not verification.get("missing_model"):
                try:
                    dup_ids = list(
                        self._controller.find_anki_duplicates(
                            note_type, primary_field, primary_value,
                        )
                        or []
                    )
                except Exception:
                    logger.exception(
                        "find_anki_duplicates failed for %r.%r",
                        note_type,
                        primary_field,
                    )

            if not self._closed:
                self._check_finished.emit(seq, verification, dup_ids)

        threading.Thread(target=bg, daemon=True).start()

    def _on_save(self) -> None:
        if self._saving:
            return

        deck = self.current_deck()
        note_type = self.current_note_type()
        fields = self.collect_fields()
        valid_tags, rejected_tags = self.collect_tags()
        primary_field = BR_PRIMARY_FIELD.get(note_type, "")

        if not deck:
            self._show_footer_error("Choose a target deck.")
            return
        if not self._schema_ok and not self._fallback_mode:
            self._show_footer_error("Cannot export until the BR note type schema is valid in Anki.")
            return
        if not self._fallback_mode:
            if rejected_tags:
                self._show_footer_error(f"Fix invalid tag(s): {', '.join(rejected_tags)}")
                return
            if primary_field and not fields.get(primary_field, "").strip():
                self._show_footer_error(f"Primary field '{primary_field}' cannot be empty.")
                return
            prod_check = validate_production_cue(note_type, fields)
            if not prod_check["ok"]:
                self._show_footer_error(prod_check["warning"])
                return

        clip_bytes = self._selected_audio_clip()
        clip_filename = ""
        if clip_bytes:
            slug = _NON_SLUG_RE.sub("_", _clean_str(fields.get(primary_field) or "clip").lower()).strip("_") or "clip"
            clip_filename = f"sub2anki_{slug}_{int(time.time() * 1000)}.wav"

        self._saving = True
        self._status_lbl.hide()
        self._save_btn.setEnabled(False)
        self._save_btn.setText("Saving…")

        def bg() -> None:
            try:
                if clip_bytes and clip_filename and hasattr(self._controller, "store_anki_media"):
                    media_res = self._controller.store_anki_media(clip_filename, clip_bytes)
                    if isinstance(media_res, dict) and media_res.get("success"):
                        saved_name = media_res.get("filename") or clip_filename
                        if "audio" in fields:
                            fields["audio"] = f"[sound:{saved_name}]"

                if self._fallback_mode:
                    done_ev = threading.Event()
                    box: list[dict] = []
                    self._controller.save_to_anki(
                        self._word,
                        deck,
                        self._src_lang,
                        on_ready=lambda res: (box.append(res), done_ev.set()),
                    )
                    done_ev.wait(timeout=15.0)
                    result = box[0] if box else {"success": False, "error": "Timed out saving to Anki."}
                else:
                    result = self._controller.add_br_note(deck, note_type, fields, valid_tags)
            except Exception as exc:
                logger.exception("add_br_note failed for deck=%r note_type=%r", deck, note_type)
                result = {"success": False, "error": str(exc)}
            if not self._closed:
                self._save_finished.emit(result if isinstance(result, dict) else {"success": False, "error": "Invalid response."})

        threading.Thread(target=bg, daemon=True).start()

    # ── GUI-thread slots ──────────────────────────────────────────────
    def _on_decks_loaded(self, anki_ok: bool, decks: list) -> None:
        if self._closed:
            return
        try:
            self._anki_connected = bool(anki_ok)
            self._deck_combo.clear()
            if decks:
                self._deck_combo.addItems([str(d) for d in decks])
                self._deck_combo.setEnabled(True)
                rec_idx = self._deck_combo.findText(self._recommended_deck)
                if rec_idx >= 0:
                    self._deck_combo.setCurrentIndex(rec_idx)
            elif anki_ok:
                self._deck_combo.setEnabled(False)
                self._deck_combo.addItem("No decks found")
            else:
                self._deck_combo.setEnabled(False)
                self._deck_combo.addItem("Anki unavailable")

            if anki_ok:
                self._conn_lbl.setText("Connected to Anki")
                self._conn_lbl.setStyleSheet(f"color: {_MINT}; font-size: 11px; font-weight: 600;")
                self._schedule_schema_and_dup_check()
            else:
                self._conn_lbl.setText("Anki unavailable — start Anki with AnkiConnect")
                self._conn_lbl.setStyleSheet(f"color: {_RED}; font-size: 11px; font-weight: 600;")
                self._schema_ok = False
                self._show_schema_banner(
                    "Could not connect to AnkiConnect (localhost:8765). Start Anki and reopen.",
                    severe=True,
                )
                self._update_save_enabled()
        except Exception:
            logger.exception("Failed handling _on_decks_loaded")
            self._show_footer_error("Unexpected error loading Anki decks.")

    def _on_note_type_changed(self, note_type: str) -> None:
        if self._closed or note_type not in BR_NOTE_FIELDS:
            return
        try:
            self._dup_banner.hide()
            self._schema_banner.hide()
            self._rebuild_field_inputs(note_type)
            if self._anki_connected:
                self._schedule_schema_and_dup_check()
        except Exception:
            logger.exception("Failed switching note type to %r", note_type)

    def _on_primary_field_edited(self) -> None:
        if self._closed:
            return
        self._update_save_enabled()
        if self._anki_connected:
            self._dup_timer.start()

    def _on_check_finished(self, seq: int, verification: dict, dup_ids: list) -> None:
        if self._closed or seq != self._check_seq:
            return
        try:
            if verification.get("ok"):
                self._schema_ok = True
                self._fallback_mode = False
                self._schema_banner.hide()
            elif verification.get("missing_model"):
                # New user without BR::* models installed: allow built-in template export
                self._schema_ok = False
                self._fallback_mode = True
                self._show_schema_banner(
                    f"{self.current_note_type()} not found in Anki — saving will use the built-in 'Subtitles to Anki' template.",
                    severe=False,
                )
            else:
                self._schema_ok = False
                self._fallback_mode = False
                msg = self._format_schema_warning(verification)
                self._show_schema_banner(msg, severe=True)

            if dup_ids:
                count = len(dup_ids)
                noun = "match" if count == 1 else "matches"
                self._dup_banner.setText(f"Possible duplicate already in Anki ({count} {noun})")
                self._dup_banner.show()
            else:
                self._dup_banner.hide()

            self._update_save_enabled()
        except Exception:
            logger.exception("Failed handling _on_check_finished")

    def _on_tags_changed(self) -> None:
        if self._closed:
            return
        try:
            valid, rejected = self.collect_tags()
            if rejected:
                self._tags_valid = False
                self._tags_feedback.setText(f"Rejected tag(s): {', '.join(rejected)}")
                self._tags_feedback.setStyleSheet(f"color: {_AMBER}; font-size: 11px;")
            elif valid:
                self._tags_valid = True
                self._tags_feedback.setText(f"{len(valid)} valid Appendix B tag(s)")
                self._tags_feedback.setStyleSheet(f"color: {_MUTED_DARK}; font-size: 11px;")
            else:
                self._tags_valid = True
                self._tags_feedback.setText(
                    "Optional Appendix B tags (e.g. pos::verb register::informal)"
                )
                self._tags_feedback.setStyleSheet(f"color: {_MUTED_DARK}; font-size: 11px;")
            self._update_save_enabled()
        except Exception:
            logger.exception("Failed validating tags")

    def _apply_save_result(self, result: dict) -> None:
        if self._closed:
            return
        try:
            self._saving = False
            self._save_btn.setText("Save to Anki")
            if result.get("success"):
                self.saved.emit()
                self.accept()
            else:
                self._show_footer_error(str(result.get("error") or "Failed to save note to Anki."))
                self._update_save_enabled()
        except Exception:
            logger.exception("Failed handling _apply_save_result: %r", result)
            self._saving = False
            self._save_btn.setText("Save to Anki")
            self._show_footer_error("Unexpected error saving note.")
            self._update_save_enabled()

    # ── data merging & helpers ────────────────────────────────────────
    @staticmethod
    def _merge_linguistic_data(word_obj, linguistic_data: dict) -> dict:
        merged: dict = {}

        # 1. Start with Word fallback fields (never fabricating missing data)
        if word_obj is not None:
            word_text = _clean_str(getattr(word_obj, "text", ""))
            if word_text:
                merged["clicked_form"] = word_text

            simple = getattr(word_obj, "simple_result", None) or {}
            detail_wrap = getattr(word_obj, "detail_result", None) or {}
            details = detail_wrap.get("details", {}) if isinstance(detail_wrap, dict) else {}

            simple_def = _clean_str(simple.get("definition"))
            if simple_def and simple_def != "No definition found.":
                merged["meaning_en"] = simple_def

            pos = _clean_str(details.get("partOfSpeech")) or _clean_str(simple.get("grammar"))
            if pos:
                merged["pos"] = pos

        # 2. Overlay authoritative linguistic_data (never copying source_sentence -> example_pt)
        if isinstance(linguistic_data, dict):
            for key, value in linguistic_data.items():
                if isinstance(value, str) and value.strip():
                    merged[key] = value.strip()

            # Normalize ContextualResolution-style aliases if present
            if not merged.get("pos") and _clean_str(linguistic_data.get("part_of_speech")):
                merged["pos"] = _clean_str(linguistic_data.get("part_of_speech"))
            if not merged.get("meaning_en") and _clean_str(linguistic_data.get("contextual_meaning")):
                merged["meaning_en"] = _clean_str(linguistic_data.get("contextual_meaning"))
            if not merged.get("canonical_form"):
                for alias in ("detected_chunk", "lemma"):
                    val = _clean_str(linguistic_data.get(alias))
                    if val:
                        merged["canonical_form"] = val
                        break

            raw_morph = linguistic_data.get("morphology")
            if isinstance(raw_morph, dict) and not merged.get("morphology"):
                parts = [f"{k}: {v}" for k, v in raw_morph.items() if _clean_str(v)]
                if parts:
                    merged["morphology"] = " · ".join(parts)

            # Only populate example_pt/example_en from explicit learning_examples distinct from source_sentence
            examples = linguistic_data.get("learning_examples")
            if isinstance(examples, list) and examples and not merged.get("example_pt"):
                norm_src = _normalize_text(merged.get("source_sentence", ""))
                for item in examples:
                    if not isinstance(item, dict):
                        continue
                    ex_pt = _clean_str(item.get("pt"))
                    if ex_pt and (not norm_src or _normalize_text(ex_pt) != norm_src):
                        merged["example_pt"] = ex_pt
                        ex_en = _clean_str(item.get("en"))
                        if ex_en and not merged.get("example_en"):
                            merged["example_en"] = ex_en
                        break

        return merged

    def _extract_scene_clips(self) -> None:
        if not hasattr(self._controller, "extract_audio_clip"):
            return
        ld = self._linguistic_data
        s_start, s_end = ld.get("sentence_start_sec"), ld.get("sentence_end_sec")
        if isinstance(s_start, (int, float)) and isinstance(s_end, (int, float)) and s_end > s_start:
            self._sentence_clip = self._controller.extract_audio_clip(float(s_start), float(s_end), pad_sec=0.15)
        w_start, w_end = ld.get("word_start_sec"), ld.get("word_end_sec")
        if isinstance(w_start, (int, float)) and isinstance(w_end, (int, float)) and w_end > w_start:
            self._word_clip = self._controller.extract_audio_clip(float(w_start), float(w_end), pad_sec=0.15)

    def _selected_audio_clip(self) -> bytes | None:
        if self._audio_checkbox is None or not self._audio_checkbox.isChecked():
            return None
        scope = self._audio_scope_combo.currentData() if self._audio_scope_combo is not None else "sentence"
        if scope == "word" and self._word_clip:
            return self._word_clip
        return self._sentence_clip or self._word_clip

    def _on_play_audio(self) -> None:
        clip = self._selected_audio_clip()
        if not clip or winsound is None:
            return
        try:
            winsound.PlaySound(clip, winsound.SND_MEMORY | winsound.SND_ASYNC)
        except Exception:
            logger.warning("Could not play scene audio clip preview", exc_info=True)

    def _compute_recommendation(self) -> tuple[str, str, str]:
        ld = self._linguistic_data
        note_type, deck, rationale = recommend_note_type_and_deck(
            pos=_clean_str(self._merged_data.get("pos")),
            is_chunk=bool(ld.get("is_chunk") or ld.get("detected_chunk")),
            is_pattern=bool(ld.get("is_pattern") or ld.get("grammatical_construction")),
            is_morphology=bool(ld.get("is_morphology")),
            is_choice=bool(ld.get("is_choice")),
            is_grammar=bool(ld.get("is_grammar")),
            is_listening=bool(ld.get("is_listening")),
            is_culture=bool(ld.get("is_culture")),
            expression=_clean_str(
                self._merged_data.get("canonical_form") or self._merged_data.get("clicked_form")
            ),
        )
        return (note_type or "BR::Lexical", deck or "BR Portuguese::05 Chunks & Expressions", rationale)

    def _build_initial_tags(self) -> list[str]:
        candidates: list[str] = []
        raw_tags = self._linguistic_data.get("tags")
        if isinstance(raw_tags, list):
            candidates.extend(str(t) for t in raw_tags if isinstance(t, str))

        for ns, key in (("pos", "pos"), ("register", "register"), ("region", "region")):
            val = _clean_str(self._merged_data.get(key))
            if not val or "(" in val:
                continue
            slug = _slugify(val)
            if slug:
                candidates.append(f"{ns}::{slug}")

        valid, _ = validate_br_tags(candidates)
        return valid

    def _header_title(self) -> str:
        clicked = _clean_str(self._merged_data.get("clicked_form"))
        canonical = _clean_str(self._merged_data.get("canonical_form"))
        if clicked and canonical and clicked.lower() != canonical.lower():
            return f"{clicked}  →  {canonical}"
        return canonical or clicked or "New BR Card"

    def _get_field_value(self, field_name: str) -> str:
        widget = self._field_widgets.get(field_name)
        if widget is None:
            return ""
        if isinstance(widget, QPlainTextEdit):
            return widget.toPlainText().strip()
        return widget.text().strip()

    def _update_save_enabled(self) -> None:
        if self._saving:
            self._save_btn.setEnabled(False)
            return
        note_type = self.current_note_type()
        primary_field = BR_PRIMARY_FIELD.get(note_type, "")
        has_primary = bool(self._get_field_value(primary_field)) if primary_field else False
        has_deck = self._deck_combo.isEnabled() and bool(self.current_deck())
        self._save_btn.setEnabled(
            self._anki_connected
            and (self._schema_ok or self._fallback_mode)
            and (self._tags_valid or self._fallback_mode)
            and has_deck
            and has_primary
        )

    def _show_schema_banner(self, message: str, severe: bool) -> None:
        color = _RED if severe else _AMBER
        bg = Theme.rgba(_RED if severe else _AMBER, 34)
        self._schema_banner.setText(message)
        self._schema_banner.setStyleSheet(
            f"background: {bg}; border: 1px solid {color}; border-radius: 8px; "
            f"color: {_FG_DARK}; padding: 8px 10px; font-size: 12px;"
        )
        self._schema_banner.show()

    def _show_footer_error(self, message: str) -> None:
        self._status_lbl.setText(message)
        self._status_lbl.setStyleSheet(f"color: {_RED}; font-size: 12px;")
        self._status_lbl.show()

    @staticmethod
    def _format_schema_warning(verification: dict) -> str:
        if verification.get("missing_model"):
            return str(
                verification.get("error")
                or "Selected BR note type is missing in Anki. Create it in Anki first; export is disabled."
            )
        missing = verification.get("missing_fields") or []
        extra = verification.get("extra_fields") or []
        parts: list[str] = []
        if missing:
            parts.append(f"missing fields: {', '.join(missing)}")
        if extra:
            parts.append(f"extra fields: {', '.join(extra)}")
        if parts:
            return f"Schema mismatch ({'; '.join(parts)}). Export disabled."
        return str(verification.get("error") or "Schema verification failed. Export disabled.")

    @staticmethod
    def _field_caption(text: str, accent: bool = False) -> QLabel:
        lbl = QLabel(text)
        color = _MINT if accent else _MUTED_DARK
        weight = "600" if accent else "500"
        lbl.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: {weight};")
        return lbl

    @staticmethod
    def _build_stylesheet() -> str:
        warn_bg = Theme.rgba(_AMBER, 34)
        quote_bg = Theme.rgba(_MINT, 18)
        return f"""
        QDialog {{
            background: {_BG_DARK};
            color: {_FG_DARK};
            font-family: {Theme.FONT_FAMILY};
            font-size: 13px;
        }}
        QLabel#dialogTitle {{
            color: {_FG_DARK};
            font-size: 17px;
            font-weight: 700;
        }}
        QLabel#connStatus {{
            color: {_MUTED_DARK};
            font-size: 11px;
        }}
        QLabel#mutedHint {{
            color: {_MUTED_DARK};
            font-size: 11px;
        }}
        QFrame#selectorCard {{
            background: {_CARD_DARK};
            border: 1px solid {_BORDER_DARK};
            border-radius: 10px;
        }}
        QFrame#quoteCard {{
            background: {quote_bg};
            border: 1px solid {Theme.rgba(_MINT, 80)};
            border-radius: 8px;
        }}
        QLabel#quoteHeading {{
            color: {_MINT};
            font-size: 11px;
            font-weight: 600;
        }}
        QLabel#quoteText {{
            color: {_FG_DARK};
            font-size: 12px;
        }}
        QLabel#warnBanner {{
            background: {warn_bg};
            border: 1px solid {_AMBER};
            border-radius: 8px;
            color: {_FG_DARK};
            padding: 8px 10px;
            font-size: 12px;
        }}
        QScrollArea#fieldsScroll, QWidget#fieldsContainer {{
            background: transparent;
        }}
        QComboBox, QLineEdit, QPlainTextEdit {{
            background: {_SURFACE_DARK};
            color: {_FG_DARK};
            border: 1px solid {_BORDER_DARK};
            border-radius: 6px;
            padding: 5px 8px;
            font-size: 12px;
            selection-background-color: {_MINT};
            selection-color: {_BG_DARK};
        }}
        QComboBox:hover, QLineEdit:hover, QPlainTextEdit:hover {{
            border-color: {_MINT};
        }}
        QComboBox QAbstractItemView {{
            background: {_SURFACE_DARK};
            color: {_FG_DARK};
            border: 1px solid {_BORDER_DARK};
            selection-background-color: {_MINT};
            selection-color: {_BG_DARK};
            outline: none;
        }}
        QPushButton {{
            background: {_SURFACE_DARK};
            border: 1px solid {_BORDER_DARK};
            border-radius: 8px;
            padding: 8px 16px;
            color: {_FG_DARK};
            font-size: 13px;
        }}
        QPushButton:hover:!disabled {{
            background: {_SURFACE_HOVER_DARK};
            border-color: {_MINT};
        }}
        QPushButton#mintPrimaryBtn {{
            background: {_MINT};
            border: none;
            color: {_BG_DARK};
            font-weight: 700;
        }}
        QPushButton#mintPrimaryBtn:hover:!disabled {{
            background: {_MINT_HOVER};
        }}
        QPushButton:disabled {{
            background: {_SURFACE_DARK};
            color: {_MUTED_DARK};
            border: 1px solid {_BORDER_DARK};
        }}
        """


def _clean_str(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _slugify(value: str) -> str:
    return _NON_SLUG_RE.sub("_", value.strip().lower()).strip("_")


def _normalize_text(text: str) -> str:
    cleaned = _NON_WORD_RE.sub("", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()

