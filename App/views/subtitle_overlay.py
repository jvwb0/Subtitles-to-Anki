# views/subtitle_overlay.py
"""
GPU-accelerated Qt Quick (QML) subtitle overlay with a separate floating
contextual dictionary card window.

Architecture:
- SubtitleBar.qml: fixed-geometry frameless transparent window at the bottom
  center of the primary screen. It NEVER resizes when hovering words or
  opening/closing the dictionary card, eliminating subtitle blink/stutter.
- WordCardWindow.qml: separate frameless transparent window positioned right
  above the hovered/clicked word, with smooth GPU fade/slide animations.
"""

from html import escape as html_escape
import inspect
from pathlib import Path
import re

from PySide6.QtCore import QLocale, QObject, QTimer, QUrl, Property, Signal, Slot, Qt
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication

from services.br_spoken_lexicon import (
    clean_wiktionary_definition,
    detect_br_chunk,
    lookup_spoken_form,
    rank_senses_for_context,
)
from services.definition_service import (
    LANG_NAMES,
    SKIP_TAGS,
    is_inflection_definition,
    pick_forms,
    pick_pronunciations,
)
from utils.app_logger import get_logger

logger = get_logger(__name__)

MAX_SENSES = 4
HIDE_DELAY_MS = 220
CARD_FADE_MS = 145
_MEANING_RE = re.compile(r"^Meaning\s*\(([^)]+)\):\s*(.+)$", re.DOTALL)
_INFLECTION_QUOTE_RE = re.compile(r'^inflection of\s+"([^"]+)"$', re.IGNORECASE)
_EDGE_PUNCT = " \t\n\r.,!?;:\"'()[]{}…¡¿«»—–"
_NOISY_SENSE_TAGS = frozenset({
    "transitive",
    "intransitive",
    "ditransitive",
    "ambitransitive",
    "copulative",
    "reflexive",
    "pronominal",
    "ergative",
    "impersonal",
    "auxiliary",
})


def _clean_display_word(text: str) -> str:
    """Strip surrounding punctuation for card headword & TTS, preserving internal hyphens/apostrophes."""
    cleaned = (text or "").strip(_EDGE_PUNCT)
    return cleaned or (text or "").strip()


def _format_morphology(morph) -> str:
    """Format a spoken-lexicon morphology dict or string into a compact label."""
    if not morph:
        return ""
    if isinstance(morph, str):
        return morph.strip()
    if isinstance(morph, dict):
        return " · ".join(str(v).strip() for v in morph.values() if v)
    return ""


def _filter_sense_tags(tags: list[str] | None) -> list[str]:
    """Strip noisy syntactic valency tags while keeping learner-useful register/region tags."""
    out: list[str] = []
    for tag in tags or []:
        if not tag:
            continue
        text = str(tag).strip()
        low = text.lower()
        if low in _NOISY_SENSE_TAGS:
            continue
        if any(
            tok in low
            for tok in ("transitive", "ditransitive", "copulative", "reflexive", "pronominal")
        ):
            continue
        out.append(text)
    return out


def _format_pronunciation_short(pron: dict, src_lang: str) -> str:
    """Format a single concise pronunciation for the compact hover card."""
    text = (pron.get("text") or "").strip()
    if not text:
        return ""
    tags = [t for t in (pron.get("tags") or []) if t]
    if src_lang == "pt":
        tags = [t for t in tags if t.lower() not in ("brazil", "br", "pt-br")]
    return f"{text} ({', '.join(tags)})" if tags else text


def _pick_primary_and_extra_prons(prons: list[dict], src_lang: str) -> tuple[str, list[str]]:
    """Return (primary_compact_ipa, extra_variant_ipas) so the compact card never dumps 8 IPAs."""
    if not prons:
        return "", []
    # Prefer a phonemic /.../ transcription as the primary compact entry
    primary_idx = 0
    for idx, p in enumerate(prons):
        if (p.get("text") or "").strip().startswith("/"):
            primary_idx = idx
            break
    primary = _format_pronunciation_short(prons[primary_idx], src_lang)
    extras = []
    seen = {primary}
    for idx, p in enumerate(prons):
        if idx == primary_idx:
            continue
        formatted = _format_pronunciation_short(p, src_lang)
        if formatted and formatted not in seen:
            seen.add(formatted)
            extras.append(formatted)
    return primary, extras[:4]

_LOCALE_MAP = {
    "pt": QLocale.Language.Portuguese,
    "es": QLocale.Language.Spanish,
    "fr": QLocale.Language.French,
    "de": QLocale.Language.German,
    "it": QLocale.Language.Italian,
    "nl": QLocale.Language.Dutch,
    "pl": QLocale.Language.Polish,
    "tr": QLocale.Language.Turkish,
    "ru": QLocale.Language.Russian,
    "ja": QLocale.Language.Japanese,
    "ko": QLocale.Language.Korean,
    "zh": QLocale.Language.Chinese,
    "en": QLocale.Language.English,
}


def _parse_simple_definition(raw_def: str) -> tuple[str, str, str]:
    """Split a simple definition into (primary_meaning, usage_note, base_form)."""
    text = (raw_def or "").strip()
    if not text:
        return "", "", ""

    if "\n\n" in text:
        first, rest = text.split("\n\n", 1)
        m = _MEANING_RE.match(rest.strip())
        if m:
            return m.group(2).strip(), first.strip(), m.group(1).strip()

    return text, "", ""


def _compute_chunk_word_ids(
    sentence_words: list[tuple[int, str]],
    active_word_id: int,
    src_lang: str,
) -> list[int]:
    """Return all word IDs covered by a detected multi-word BR-PT chunk.

    Falls back to `[active_word_id]` when no multi-word chunk covers the token.
    """
    if active_word_id < 0 or not sentence_words:
        return []
    if src_lang != "pt":
        return [active_word_id]

    tokens_with_spans: list[tuple[int, str, int, int]] = []
    parts: list[str] = []
    cursor = 0
    active_text = ""
    for wid, raw_text in sentence_words:
        txt = (raw_text or "").strip()
        if not txt:
            continue
        if parts:
            cursor += 1  # space separator
        start = cursor
        end = start + len(txt)
        parts.append(txt)
        tokens_with_spans.append((wid, txt, start, end))
        cursor = end
        if wid == active_word_id:
            active_text = _clean_display_word(txt)

    if not active_text:
        return [active_word_id]

    sentence = " ".join(parts)
    chunk = detect_br_chunk(sentence, active_text)
    if not chunk or not chunk.get("span"):
        return [active_word_id]

    c_start, c_end = chunk["span"]
    covered = [
        wid for wid, _txt, s, e in tokens_with_spans
        if s < c_end and e > c_start
    ]
    return covered if active_word_id in covered else [active_word_id]


def _is_real_translation(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return False
    lower = t.lower()
    return lower not in ("translating...", "translating…", "translation unavailable")


class SubtitleOverlay(QObject):
    """Manages the fixed QML subtitle bar and the floating QML word card."""

    BOTTOM_MARGIN = 48
    BAR_HEIGHT = 180
    MAX_WIDTH = 920
    WIDTH_RATIO = 0.72
    MAX_CACHED_WORDS = 120

    english_toggled = Signal(bool)
    word_looked_up = Signal(dict)
    word_saved = Signal(int)

    # Thread-safe internal signals (background threads emit; GUI thread handles)
    _words_signal = Signal(list)
    _translation_signal = Signal(str)
    _hover_ready_signal = Signal(object, int)
    _details_ready_signal = Signal(object, int)
    _enrichment_ready_signal = Signal(int, int, dict)
    _anki_ready_signal = Signal(object, int)

    # QML property notify signals
    wordsChanged = Signal()
    translationChanged = Signal()
    cardStateChanged = Signal()
    cardContentChanged = Signal()
    detailsChanged = Signal()
    modalOpenChanged = Signal()

    def __init__(self, controller, get_source_lang=None, get_target_lang=None):
        super().__init__()
        self._controller = controller
        self._get_src_lang = get_source_lang or (lambda: "en")
        self._get_tgt_lang = get_target_lang or (lambda: "en")

        # Subtitle state
        self._words: list = []
        self._word_dicts: list[dict] = []
        self._word_lookup: dict[int, object] = {}
        self._translation_text = ""
        self._translation_visible = False

        # Card state
        self._active_word_id: int = -1
        self._active_chunk_word_ids: list[int] = []
        self._active_word_text = ""
        self._active_sentence_words: list[tuple[int, str]] = []
        self._active_sentence_translation = ""
        self._card_visible = False
        self._card_pinned = False
        self._card_expanded = False
        self._modal_open = False

        self._anchor_x = 0.0
        self._anchor_top = 0.0
        self._card_caret_x = 180.0

        # Card content
        self._card_loading = False
        self._card_base_form = ""
        self._card_pos = ""
        self._card_definition = ""
        self._card_usage_note = ""
        self._card_error = ""
        self._card_meta_rows: list[dict] = []
        self._card_quote_html = ""
        self._card_quote_translation = ""
        self._details_loading = False
        self._details_error = ""
        self._card_senses: list[dict] = []
        self._card_forms: list[str] = []
        self._card_extra_prons: list[str] = []
        self._card_collocations: list[str] = []
        self._card_grammar_note = ""
        self._card_learning_example: dict = {}

        self._def_cache: dict[int, dict] = {}
        self._details_cache: dict[int, dict] = {}
        self._saved_words: set[int] = set()
        self._request_seq = 0
        self._tts = None

        # Timers for smooth hover-bridge & fade-out window hide
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(HIDE_DELAY_MS)
        self._hide_timer.timeout.connect(self._on_hide_timeout)

        self._fade_out_timer = QTimer(self)
        self._fade_out_timer.setSingleShot(True)
        self._fade_out_timer.setInterval(CARD_FADE_MS)
        self._fade_out_timer.timeout.connect(self._on_fade_out_complete)

        # Connect thread-safe signals
        self._words_signal.connect(self._apply_words)
        self._translation_signal.connect(self._apply_translation)
        self._hover_ready_signal.connect(self._apply_hover_definition)
        self._details_ready_signal.connect(self._apply_full_details)
        self._enrichment_ready_signal.connect(self._apply_contextual_enrichment)
        self._anki_ready_signal.connect(self._open_deck_picker)

        # Load QML windows on a dedicated engine
        self._bar_window = None
        self._card_window = None
        qml_dir = Path(__file__).resolve().parent / "qml"
        self._engine = QQmlApplicationEngine(self)
        self._engine.addImportPath(str(qml_dir))
        self._engine.rootContext().setContextProperty("overlayBridge", self)

        self._engine.load(QUrl.fromLocalFile(str(qml_dir / "SubtitleBar.qml")))
        self._engine.load(QUrl.fromLocalFile(str(qml_dir / "WordCardWindow.qml")))

        roots = self._engine.rootObjects()
        if len(roots) < 2:
            raise RuntimeError("Failed to load QML overlay windows")
        self._bar_window = roots[0]
        self._card_window = roots[1]

        self._position_bar()

    # ==================================================================
    # Public API (thread-safe)
    # ==================================================================

    def push_words(self, words: list):
        self._words_signal.emit(list(words) if words else [])

    def push_translation(self, text: str):
        self._translation_signal.emit(text or "")

    def clear(self):
        self._words_signal.emit([])
        self._translation_signal.emit("")

    def set_translation_visible(self, visible: bool):
        visible = bool(visible)
        if self._translation_visible != visible:
            self._translation_visible = visible
            self.translationChanged.emit()

    def show(self):
        self._position_bar()
        self._bar_window.show()

    def hide(self):
        self._close_card_immediate()
        self._bar_window.hide()

    def close(self):
        self._close_card_immediate()
        if self._bar_window is not None:
            self._bar_window.close()
        if self._card_window is not None:
            self._card_window.close()
        if self._engine is not None:
            self._engine.clearComponentCache()
            del self._bar_window
            del self._card_window
            self._bar_window = None
            self._card_window = None
            engine = self._engine
            self._engine = None
            engine.setParent(None)
            del engine

    # ==================================================================
    # QML Properties (read-only reactive bindings)
    # ==================================================================

    @Property("QVariantList", notify=wordsChanged)
    def words(self):
        return self._word_dicts

    @Property(str, notify=translationChanged)
    def translationText(self):
        return self._translation_text

    @Property(bool, notify=translationChanged)
    def translationVisible(self):
        return self._translation_visible

    @Property(int, notify=cardStateChanged)
    def activeWordId(self):
        return self._active_word_id

    @Property("QVariantList", notify=cardStateChanged)
    def activeChunkWordIds(self):
        return self._active_chunk_word_ids

    @Property(bool, notify=cardStateChanged)
    def cardVisible(self):
        return self._card_visible

    @Property(bool, notify=cardStateChanged)
    def cardPinned(self):
        return self._card_pinned

    @Property(bool, notify=cardStateChanged)
    def cardExpanded(self):
        return self._card_expanded

    @Property(float, notify=cardStateChanged)
    def cardCaretX(self):
        return self._card_caret_x

    @Property(bool, notify=modalOpenChanged)
    def modalOpen(self):
        return self._modal_open

    @Property(str, notify=cardContentChanged)
    def cardWord(self):
        return self._active_word_text

    @Property(bool, notify=cardContentChanged)
    def cardLoading(self):
        return self._card_loading

    @Property(str, notify=cardContentChanged)
    def cardBaseForm(self):
        return self._card_base_form

    @Property(str, notify=cardContentChanged)
    def cardPos(self):
        return self._card_pos

    @Property(str, notify=cardContentChanged)
    def cardDefinition(self):
        return self._card_definition

    @Property(str, notify=cardContentChanged)
    def cardUsageNote(self):
        return self._card_usage_note

    @Property(str, notify=cardContentChanged)
    def cardError(self):
        return self._card_error

    @Property("QVariantList", notify=cardContentChanged)
    def cardMetaRows(self):
        return self._card_meta_rows

    @Property(str, notify=cardContentChanged)
    def cardQuoteHtml(self):
        return self._card_quote_html

    @Property(str, notify=cardContentChanged)
    def cardQuoteTranslation(self):
        return self._card_quote_translation

    @Property(bool, notify=cardContentChanged)
    def cardSaved(self):
        return self._active_word_id in self._saved_words

    @Property(bool, notify=detailsChanged)
    def detailsLoading(self):
        return self._details_loading

    @Property(str, notify=detailsChanged)
    def detailsError(self):
        return self._details_error

    @Property("QVariantList", notify=detailsChanged)
    def cardSenses(self):
        return self._card_senses

    @Property("QVariantList", notify=detailsChanged)
    def cardForms(self):
        return self._card_forms

    @Property("QVariantList", notify=detailsChanged)
    def cardExtraProns(self):
        return self._card_extra_prons

    @Property("QVariantList", notify=detailsChanged)
    def cardCollocations(self):
        return self._card_collocations

    @Property(str, notify=detailsChanged)
    def cardGrammarNote(self):
        return self._card_grammar_note

    @Property("QVariantMap", notify=detailsChanged)
    def cardLearningExample(self):
        return self._card_learning_example

    # ==================================================================
    # QML Slots (interaction callbacks from SubtitleBar & WordCardWindow)
    # ==================================================================

    @Slot(int, float, float)
    def onWordHover(self, word_id: int, global_x: float, global_top: float):
        if self._card_pinned:
            return
        self._open_card(word_id, global_x, global_top, pin=False)

    @Slot()
    def onWordLeave(self):
        if not self._card_pinned and self._card_visible:
            self._hide_timer.start()

    @Slot(int, float, float)
    def onWordClick(self, word_id: int, global_x: float, global_top: float):
        if self._card_pinned and self._active_word_id == word_id and self._card_visible:
            self.dismissCard()
            return
        self._open_card(word_id, global_x, global_top, pin=True)

    @Slot()
    def onCardEnter(self):
        self._hide_timer.stop()

    @Slot()
    def onCardLeave(self):
        if not self._card_pinned and self._card_visible:
            self._hide_timer.start()

    @Slot()
    def dismissCard(self):
        self._hide_timer.stop()
        if not self._card_visible and not self._card_pinned:
            return
        self._card_visible = False
        self._card_pinned = False
        self._card_expanded = False
        self._active_word_id = -1
        self._active_chunk_word_ids = []
        self.cardStateChanged.emit()
        self._fade_out_timer.start()

    @Slot()
    def togglePin(self):
        if not self._card_visible:
            return
        self._card_pinned = not self._card_pinned
        self.cardStateChanged.emit()
        if self._card_pinned:
            self._card_window.requestActivate()

    @Slot()
    def toggleExpanded(self):
        if self._active_word_id < 0:
            return
        self._card_pinned = True
        self._card_expanded = not self._card_expanded
        self.cardStateChanged.emit()

        if self._card_expanded:
            cached = self._details_cache.get(self._active_word_id)
            if cached is not None:
                self._apply_details_to_view(cached)
            else:
                self._details_loading = True
                self._details_error = ""
                self._card_senses = []
                self._card_forms = []
                self.detailsChanged.emit()
                self._request_details(self._active_word_id)

    @Slot(float)
    def syncCardHeight(self, height: float):
        if self._card_window is not None and (self._card_visible or self._card_window.isVisible()):
            self._position_card(int(height))

    @Slot(bool)
    def toggleEnglish(self, visible: bool):
        self._translation_visible = bool(visible)
        self.translationChanged.emit()
        self.english_toggled.emit(self._translation_visible)

    @Slot()
    def addToAnki(self):
        if self._active_word_id < 0:
            return
        self._card_pinned = True
        self.cardStateChanged.emit()
        word_id = self._active_word_id
        word = self._word_lookup.get(word_id)
        if word is None:
            return
        if word.is_definition_loaded:
            self._open_deck_picker(word, word_id)
            return
        try:
            self._controller.fetch_hover_definition(
                word,
                self._get_src_lang(),
                self._get_tgt_lang(),
                on_ready=lambda w, wid=word_id: self._anki_ready_signal.emit(w, wid),
            )
        except Exception:
            logger.exception("Failed to fetch definition before Anki export for word_id=%s", word_id)

    @Slot()
    def speakActiveWord(self):
        if not self._active_word_text:
            return
        try:
            if self._tts is None:
                from PySide6.QtTextToSpeech import QTextToSpeech
                self._tts = QTextToSpeech(self)
            lang_enum = _LOCALE_MAP.get(self._get_src_lang(), QLocale.Language.English)
            self._tts.setLocale(QLocale(lang_enum))
            self._tts.setRate(-0.08)
            self._tts.say(self._active_word_text)
        except Exception:
            logger.warning("Text-to-speech unavailable", exc_info=True)

    # ==================================================================
    # GUI-thread slots & state management
    # ==================================================================

    def _apply_words(self, words: list):
        try:
            self._words = words
            for w in words:
                self._word_lookup[w.id] = w
            self._prune_word_lookup()
            self._word_dicts = [
                {"id": w.id, "text": w.text, "state": getattr(w, "state", "confirmed")}
                for w in words
            ]
            self.wordsChanged.emit()
            if not words and not self._card_pinned:
                self.dismissCard()
        except Exception:
            logger.exception("Failed to apply subtitle words to overlay")

    def _apply_translation(self, text: str):
        try:
            if self._translation_text != text:
                self._translation_text = text
                self.translationChanged.emit()
        except Exception:
            logger.exception("Failed to apply translation text to overlay")

    def _open_card(self, word_id: int, global_x: float, global_top: float, pin: bool):
        self._hide_timer.stop()
        self._fade_out_timer.stop()

        word = self._word_lookup.get(word_id)
        if word is None:
            return

        switching = self._active_word_id != word_id
        if switching:
            self._request_seq += 1
            self._card_expanded = False
            self._details_loading = False
            self._details_error = ""
            self._card_senses = []
            self._card_forms = []
            self._card_extra_prons = []
            self._card_collocations = []
            self._card_grammar_note = ""
            self._card_learning_example = {}
            self.detailsChanged.emit()

        self._active_word_id = word_id
        self._active_word_text = _clean_display_word(word.text)
        self._active_sentence_words = [(w.id, w.text) for w in self._words]
        self._active_chunk_word_ids = _compute_chunk_word_ids(
            self._active_sentence_words, word_id, self._get_src_lang()
        )
        self._active_sentence_translation = (
            self._translation_text if _is_real_translation(self._translation_text) else ""
        )
        self._anchor_x = global_x
        self._anchor_top = global_top
        self._card_pinned = pin
        self._card_visible = True

        self._refresh_card_content()
        self._position_card(int(self._card_window.height()))
        if not self._card_window.isVisible():
            self._card_window.show()
        if pin:
            self._card_window.requestActivate()
        self.cardStateChanged.emit()

        if word_id not in self._def_cache:
            self._request_definition(word_id)

    def _on_hide_timeout(self):
        if not self._card_pinned:
            self.dismissCard()

    def _on_fade_out_complete(self):
        if not self._card_visible:
            self._card_window.hide()

    def _close_card_immediate(self):
        self._hide_timer.stop()
        self._fade_out_timer.stop()
        self._card_visible = False
        self._card_pinned = False
        self._card_expanded = False
        self._active_word_id = -1
        self._active_chunk_word_ids = []
        if self._card_window is not None:
            self._card_window.hide()
        self.cardStateChanged.emit()

    def _position_bar(self):
        screen_obj = QApplication.primaryScreen()
        if screen_obj is None:
            return
        screen = screen_obj.geometry()
        width = min(int(screen.width() * self.WIDTH_RATIO), self.MAX_WIDTH)
        height = self.BAR_HEIGHT
        x = screen.x() + (screen.width() - width) // 2
        y = screen.y() + screen.height() - self.BOTTOM_MARGIN - height
        self._bar_window.setGeometry(x, y, width, height)

    def _position_card(self, card_h: int):
        screen_obj = QApplication.primaryScreen()
        if screen_obj is None:
            return
        screen = screen_obj.geometry()
        card_w = int(self._card_window.width()) or 392
        card_h = max(120, card_h)

        left = self._anchor_x - card_w / 2.0
        left = max(screen.x() + 4, min(left, screen.x() + screen.width() - card_w - 4))
        # Sit cleanly above the subtitle bar top edge so wrapped lines are never overlapped
        top = max(screen.y() + 8, self._anchor_top - card_h - 4)

        self._card_window.setPosition(int(round(left)), int(round(top)))
        # Caret sits inside cardFrame (x offset 16 within card_window)
        self._card_caret_x = self._anchor_x - (left + 16.0)
        self.cardStateChanged.emit()

    # ==================================================================
    # Definition & Details Lookup
    # ==================================================================

    def _active_sentence_text(self) -> str:
        return " ".join(txt for _, txt in self._active_sentence_words if txt)

    def _request_definition(self, word_id: int):
        word = self._word_lookup.get(word_id)
        if word is None:
            return
        if word.is_definition_loaded:
            self._apply_hover_definition(word, word_id)
            return

        src_lang = self._get_src_lang()
        if src_lang == "pt":
            clean_word = _clean_display_word(word.text)
            if lookup_spoken_form(clean_word) is not None:
                # Seed card immediately from local spoken lexicon while online lookup runs
                self._def_cache[word_id] = self._build_definition_payload(word, word_id, src_lang)
                if self._active_word_id == word_id:
                    self._refresh_card_content()

        try:
            self._controller.fetch_hover_definition(
                word,
                src_lang,
                self._get_tgt_lang(),
                on_ready=lambda w, wid=word_id: self._hover_ready_signal.emit(w, wid),
            )
        except Exception:
            logger.exception("Failed to start hover definition lookup for word_id=%s", word_id)

    def _request_details(self, word_id: int):
        word = self._word_lookup.get(word_id)
        if word is None:
            return
        if word.detail_result is not None:
            self._apply_full_details(word, word_id)
            return
        try:
            self._controller.fetch_full_definition(
                word,
                self._get_src_lang(),
                self._get_tgt_lang(),
                on_ready=lambda w, wid=word_id: self._details_ready_signal.emit(w, wid),
            )
        except Exception:
            logger.exception("Failed to start full details lookup for word_id=%s", word_id)

    def _apply_hover_definition(self, word, word_id: int):
        try:
            payload = self._build_definition_payload(word, word_id, self._get_src_lang())
            self._def_cache[word_id] = payload
            if self._active_word_id == word_id:
                self._refresh_card_content()
            if payload.get("definition"):
                self.word_looked_up.emit({
                    "wordId": word_id,
                    "word": _clean_display_word(word.text),
                    "meaning": payload.get("definition", ""),
                    "sentence": self._active_sentence_text(),
                    "saved": word_id in self._saved_words,
                })
            self._maybe_request_enrichment(word, word_id, payload)
        except Exception:
            logger.exception("Failed to apply hover definition for word_id=%s", word_id)

    def _maybe_request_enrichment(self, word, word_id: int, def_payload: dict):
        """Trigger optional Stage 3b Qwen contextual enrichment with request_id guard."""
        if not getattr(self._controller, "has_contextual_enrichment", False):
            return
        if def_payload.get("stage") == "enriched":
            return
        sentence = self._active_sentence_text()
        if not sentence:
            return
        self._request_seq += 1
        req_id = self._request_seq
        clean_word = _clean_display_word(word.text)
        attested = [def_payload["definition"]] if def_payload.get("definition") else []
        try:
            self._controller.enrich_word_in_context(
                clicked_form=clean_word,
                source_sentence=sentence,
                src_lang=self._get_src_lang(),
                tgt_lang=self._get_tgt_lang(),
                attested_senses=attested,
                on_ready=lambda enriched, wid=word_id, rid=req_id: self._enrichment_ready_signal.emit(
                    wid, rid, enriched
                ),
            )
        except Exception:
            logger.exception("Failed to start Stage 3b enrichment for word_id=%s", word_id)

    def _apply_contextual_enrichment(self, word_id: int, request_id: int, enriched: dict):
        """Merge async Stage 3b contextual resolution only if still current."""
        try:
            if request_id != self._request_seq and word_id != self._active_word_id:
                return
            payload = dict(self._def_cache.get(word_id) or {})
            meaning = (enriched.get("contextual_meaning") or "").strip()
            if meaning:
                payload["definition"] = meaning
                payload["error"] = None
            usage = (enriched.get("usage_note") or "").strip()
            if usage:
                payload["usageNote"] = usage
            canonical = (enriched.get("canonical_form") or "").strip()
            if canonical and not payload.get("baseForm"):
                payload["baseForm"] = canonical
            ex_pt = (enriched.get("learning_example_pt") or "").strip()
            ex_en = (enriched.get("learning_example_en") or "").strip()
            if ex_pt and ex_en:
                payload["learningExample"] = {"pt": ex_pt, "en": ex_en}
                det = dict(self._details_cache.get(word_id) or {})
                if det:
                    det["learningExample"] = {"pt": ex_pt, "en": ex_en}
                    self._details_cache[word_id] = det
            payload["stage"] = "enriched"
            self._def_cache[word_id] = payload
            if self._active_word_id == word_id:
                self._refresh_card_content()
                if ex_pt and ex_en:
                    self._card_learning_example = {"pt": ex_pt, "en": ex_en}
                    self.detailsChanged.emit()
        except Exception:
            logger.exception("Failed to apply Stage 3b enrichment for word_id=%s", word_id)

    def _apply_full_details(self, word, word_id: int):
        try:
            src_lang = self._get_src_lang()
            def_payload = self._build_definition_payload(word, word_id, src_lang)
            det_payload = self._build_details_payload(word, word_id, src_lang)
            top_ranked = det_payload.get("topRankedDefinition")
            if top_ranked:
                def_payload["definition"] = top_ranked
                def_payload["error"] = None
            self._def_cache[word_id] = def_payload
            self._details_cache[word_id] = det_payload
            if self._active_word_id == word_id:
                self._refresh_card_content()
                if self._card_expanded:
                    self._apply_details_to_view(det_payload)
        except Exception:
            logger.exception("Failed to apply full details for word_id=%s", word_id)

    def _build_linguistic_data(self, word, word_id: int) -> dict:
        """Assemble structured linguistic context for Anki export."""
        def_data = self._def_cache.get(word_id) or {}
        det_data = self._details_cache.get(word_id) or {}
        clean_word = _clean_display_word(word.text)
        base_form = det_data.get("baseForm") or def_data.get("baseForm") or ""
        chunk = def_data.get("chunk") or det_data.get("chunk")
        is_chunk = bool(chunk and chunk.get("kind") == "chunk")
        canonical = (
            (chunk.get("canonical_form") if is_chunk else "")
            or base_form
            or clean_word
        )
        return {
            "clicked_form": clean_word,
            "canonical_form": canonical,
            "lemma": base_form or clean_word,
            "pos": det_data.get("pos") or def_data.get("pos") or word.grammar or "",
            "meaning_en": def_data.get("definition") or clean_wiktionary_definition(word.definition),
            "usage_note": def_data.get("usageNote") or det_data.get("grammarNote") or "",
            "spoken_form": def_data.get("spokenForm") or "",
            "morphology": def_data.get("morphology") or "",
            "register": def_data.get("register") or "",
            "region": def_data.get("region") or "",
            "literal_meaning": (chunk.get("literal_meaning") or "") if chunk else "",
            "is_chunk": is_chunk,
            "collocations": list(det_data.get("collocations") or []),
            "source_sentence": self._active_sentence_text(),
            "source_translation": self._active_sentence_translation,
            "sentence_start_sec": (getattr(self, "_words", None) or [None])[0].startTime if getattr(self, "_words", None) else None,
            "sentence_end_sec": getattr(self, "_words", None)[-1].endTime if getattr(self, "_words", None) else None,
            "word_start_sec": getattr(word, "startTime", None),
            "word_end_sec": getattr(word, "endTime", None),
        }

    def _open_deck_picker(self, word, word_id: int):
        try:
            from views.deck_picker import DeckPickerDialog

            self._modal_open = True
            self.modalOpenChanged.emit()
            linguistic_data = self._build_linguistic_data(word, word_id)
            params = inspect.signature(DeckPickerDialog.__init__).parameters
            kwargs = {"parent": None}
            if "linguistic_data" in params or any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
            ):
                kwargs["linguistic_data"] = linguistic_data
            dlg = DeckPickerDialog(self._controller, word, self._get_src_lang(), **kwargs)
            dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

            def _on_saved():
                self._saved_words.add(word_id)
                self.word_saved.emit(word_id)
                if self._active_word_id == word_id:
                    self.cardContentChanged.emit()

            dlg.saved.connect(_on_saved)
            dlg.exec()
        except Exception:
            logger.exception("Failed to open DeckPickerDialog for word_id=%s", word_id)
        finally:
            self._modal_open = False
            self.modalOpenChanged.emit()

    def _refresh_card_content(self):
        wid = self._active_word_id
        def_data = self._def_cache.get(wid)
        det_data = self._details_cache.get(wid)

        self._card_base_form = (det_data and det_data.get("baseForm")) or (def_data and def_data.get("baseForm")) or ""
        self._card_pos = (det_data and det_data.get("pos")) or (def_data and def_data.get("pos")) or ""

        if def_data is None:
            self._card_loading = True
            self._card_definition = ""
            self._card_usage_note = ""
            self._card_error = ""
        elif def_data.get("error"):
            self._card_loading = False
            self._card_definition = ""
            self._card_usage_note = ""
            self._card_error = def_data["error"]
        else:
            self._card_loading = False
            self._card_definition = def_data.get("definition") or "No definition found."
            self._card_usage_note = def_data.get("usageNote") or ""
            self._card_error = ""

        # Compact learner metadata — omit Language & duplicate POS; only show high-signal fields
        src_lang = self._get_src_lang()
        pairs: list[tuple[str, str]] = []
        if self._card_base_form and self._card_base_form.lower() != self._active_word_text.lower():
            pairs.append(("Lemma:", self._card_base_form))
        if def_data and def_data.get("spokenForm"):
            pairs.append(("Spoken:", def_data["spokenForm"]))
        if def_data and def_data.get("morphology"):
            pairs.append(("Form:", def_data["morphology"]))
        if def_data and def_data.get("register"):
            pairs.append(("Register:", def_data["register"]))
        if def_data and def_data.get("region"):
            pairs.append(("Region:", def_data["region"]))
        if det_data and det_data.get("pronunciations"):
            primary_ipa, _ = _pick_primary_and_extra_prons(det_data["pronunciations"], src_lang)
            if primary_ipa:
                pairs.append(("Pronunciation:", primary_ipa))

        self._card_meta_rows = []
        for k, v in pairs:
            self._card_meta_rows.append({"text": k, "isKey": True})
            self._card_meta_rows.append({"text": v, "isKey": False})

        # Quote box
        if self._active_sentence_words:
            parts = [
                f"<b>{html_escape(txt)}</b>" if w_id == wid else html_escape(txt)
                for w_id, txt in self._active_sentence_words
            ]
            self._card_quote_html = " ".join(parts)
            self._card_quote_translation = self._active_sentence_translation
        else:
            self._card_quote_html = ""
            self._card_quote_translation = ""

        self.cardContentChanged.emit()

    def _apply_details_to_view(self, det_data: dict):
        self._details_loading = False
        self._details_error = det_data.get("error") or ""
        self._card_senses = [
            {
                "definition": s["definition"],
                "tagsText": ", ".join(_filter_sense_tags(s.get("tags"))),
                "example": (s.get("examples") or [""])[0],
                "synonyms": ", ".join(s.get("synonyms") or []),
                "antonyms": ", ".join(s.get("antonyms") or []),
            }
            for s in det_data.get("senses", [])
        ]
        self._card_forms = [
            f"{f['word']} · {', '.join(f['tags'])}" if f.get("tags") else f["word"]
            for f in det_data.get("forms", [])
        ]
        _, extra_prons = _pick_primary_and_extra_prons(
            det_data.get("pronunciations", []),
            self._get_src_lang(),
        )
        self._card_extra_prons = extra_prons
        self._card_collocations = list(det_data.get("collocations") or [])
        self._card_grammar_note = det_data.get("grammarNote") or ""
        self._card_learning_example = dict(det_data.get("learningExample") or {})
        self.detailsChanged.emit()

    def _prune_word_lookup(self):
        if len(self._word_lookup) <= self.MAX_CACHED_WORDS:
            return
        keep_ids = {w.id for w in self._words}
        if self._active_word_id >= 0:
            keep_ids.add(self._active_word_id)
        for wid in list(self._word_lookup.keys()):
            if wid not in keep_ids and len(self._word_lookup) > self.MAX_CACHED_WORDS:
                del self._word_lookup[wid]
                self._def_cache.pop(wid, None)
                self._details_cache.pop(wid, None)

    def _build_definition_payload(self, word, word_id: int, src_lang: str) -> dict:
        clean_word = _clean_display_word(word.text)
        sentence_text = self._active_sentence_text()
        result = word.simple_result or {}
        has_error = bool(result.get("error"))

        if has_error:
            meaning, usage_note, base_form, pos = "", "", "", ""
        else:
            raw_meaning, usage_note, base_form = _parse_simple_definition(word.definition)
            meaning = clean_wiktionary_definition(raw_meaning)
            pos = word.grammar or ""

        spoken_form = ""
        morphology = ""
        register = ""
        region = ""
        chunk = None

        if src_lang == "pt":
            spoken = lookup_spoken_form(clean_word)
            chunk = detect_br_chunk(sentence_text, clean_word)

            if spoken:
                base_form = spoken.get("lemma") or base_form
                pos = spoken.get("pos") or pos
                spoken_form = spoken.get("spoken_form") or ""
                morphology = _format_morphology(spoken.get("morphology"))
                register = spoken.get("register") or ""
                region = spoken.get("region") or ""
                spoken_meaning = clean_wiktionary_definition(spoken.get("meaning_en") or "")
                if (
                    has_error
                    or not meaning
                    or meaning.lower() == "no definition found."
                    or is_inflection_definition(meaning)
                ):
                    meaning = spoken_meaning
                    has_error = False
                if spoken.get("note") and (not usage_note or is_inflection_definition(usage_note)):
                    usage_note = spoken["note"]

            if word.details:
                raw_senses = word.details.get("senses", [])
                if not base_form and raw_senses:
                    m = _INFLECTION_QUOTE_RE.match((raw_senses[0].get("definition") or "").strip())
                    if m:
                        base_form = m.group(1).strip()
                filtered = [s for s in raw_senses if not (set(s.get("tags", [])) & SKIP_TAGS)]
                real = [s for s in filtered if not is_inflection_definition(s.get("definition", ""))]
                infl = [s for s in filtered if is_inflection_definition(s.get("definition", ""))]
                ranked = rank_senses_for_context(
                    base_form or clean_word,
                    real or infl,
                    sentence_text,
                    clean_word,
                )
                if ranked:
                    top_def = clean_wiktionary_definition(ranked[0].get("definition") or "")
                    if top_def and not is_inflection_definition(top_def):
                        meaning = top_def
                        has_error = False

            if chunk:
                canonical = chunk.get("canonical_form") or chunk.get("matched_text") or ""
                chunk_meaning = chunk.get("meaning_en") or ""
                if not usage_note and canonical:
                    usage_note = (
                        f"Part of expression: {canonical} — {chunk_meaning}"
                        if chunk_meaning
                        else f"Part of expression: {canonical}"
                    )
                if not register and chunk.get("register"):
                    register = chunk["register"]
                if has_error and chunk_meaning:
                    meaning = chunk_meaning
                    has_error = False

        if has_error:
            return {
                "wordId": word_id,
                "text": clean_word,
                "baseForm": "",
                "pos": "",
                "definition": "",
                "usageNote": "",
                "spokenForm": "",
                "morphology": "",
                "register": "",
                "region": "",
                "sourceLang": src_lang,
                "sourceLangName": LANG_NAMES.get(src_lang, src_lang),
                "error": result["error"],
            }

        payload = {
            "wordId": word_id,
            "text": clean_word,
            "baseForm": base_form,
            "pos": pos,
            "definition": meaning or "No definition found.",
            "usageNote": usage_note,
            "spokenForm": spoken_form,
            "morphology": morphology,
            "register": register,
            "region": region,
            "sourceLang": src_lang,
            "sourceLangName": LANG_NAMES.get(src_lang, src_lang),
            "error": None,
        }
        if chunk:
            payload["chunk"] = chunk
        return payload

    def _build_details_payload(self, word, word_id: int, src_lang: str) -> dict:
        clean_word = _clean_display_word(word.text)
        sentence_text = self._active_sentence_text()
        simple_result = word.simple_result or {}
        detail_result = word.detail_result or {}

        spoken = lookup_spoken_form(clean_word) if src_lang == "pt" else None
        chunk = detect_br_chunk(sentence_text, clean_word) if src_lang == "pt" else None

        if simple_result.get("error") and detail_result.get("error") and not spoken and not chunk:
            return {
                "wordId": word_id,
                "text": clean_word,
                "baseForm": "",
                "pos": "",
                "pronunciations": [],
                "senses": [],
                "forms": [],
                "collocations": [],
                "grammarNote": "",
                "error": simple_result["error"],
            }

        details = word.details or {}
        pos = details.get("partOfSpeech") or word.grammar or (spoken.get("pos") if spoken else "") or ""
        raw_primary, _, base_form = _parse_simple_definition(word.definition)
        primary_def = clean_wiktionary_definition(raw_primary)
        if spoken and spoken.get("lemma"):
            base_form = spoken["lemma"]

        raw_senses = details.get("senses", [])
        if not base_form and raw_senses:
            m = _INFLECTION_QUOTE_RE.match((raw_senses[0].get("definition") or "").strip())
            if m:
                base_form = m.group(1).strip()

        prons = [
            {"text": p.get("text", ""), "tags": p.get("tags", [])}
            for p in pick_pronunciations(details.get("pronunciations", []), src_lang)
            if p.get("text")
        ]

        filtered = [s for s in raw_senses if not (set(s.get("tags", [])) & SKIP_TAGS)]
        real = [s for s in filtered if not is_inflection_definition(s.get("definition", ""))]
        infl = [s for s in filtered if is_inflection_definition(s.get("definition", ""))]
        candidates = real or infl

        top_ranked_def = ""
        if src_lang == "pt":
            ranked = rank_senses_for_context(
                base_form or clean_word,
                candidates,
                sentence_text,
                clean_word,
            )
            chosen = ranked[:MAX_SENSES]
            if chosen:
                cand_top = clean_wiktionary_definition(chosen[0].get("definition") or "")
                if cand_top and not is_inflection_definition(cand_top):
                    top_ranked_def = cand_top
                    primary_def = cand_top
        else:
            chosen = candidates[:MAX_SENSES]

        senses_out = []
        for s in chosen:
            defi = clean_wiktionary_definition(s.get("definition") or "")
            if not defi or defi == primary_def:
                continue
            senses_out.append(
                {
                    "definition": defi,
                    "tags": _filter_sense_tags(s.get("tags", [])),
                    "examples": (s.get("examples") or [])[:2],
                    "synonyms": (s.get("synonyms") or [])[:6],
                    "antonyms": (s.get("antonyms") or [])[:6],
                }
            )

        forms_out = [
            {"word": f.get("word", ""), "tags": f.get("tags", [])}
            for f in pick_forms(details.get("forms", []))
            if f.get("word")
        ]

        collocations: list[str] = []
        grammar_note = ""
        if chunk:
            canonical = chunk.get("canonical_form") or chunk.get("matched_text") or ""
            chunk_meaning = chunk.get("meaning_en") or ""
            if canonical:
                collocations.append(f"{canonical} — {chunk_meaning}" if chunk_meaning else canonical)
            if chunk.get("note"):
                grammar_note = chunk["note"]
        if spoken and spoken.get("note") and not grammar_note:
            grammar_note = spoken["note"]

        err = detail_result.get("error")
        if err and (spoken or chunk):
            err = None

        payload = {
            "wordId": word_id,
            "text": clean_word,
            "baseForm": base_form,
            "pos": pos,
            "pronunciations": prons,
            "senses": senses_out,
            "forms": forms_out,
            "collocations": collocations,
            "grammarNote": grammar_note,
            "topRankedDefinition": top_ranked_def,
            "error": err,
        }
        if chunk:
            payload["chunk"] = chunk
        return payload