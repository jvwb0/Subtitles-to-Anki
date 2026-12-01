"""GPU-accelerated Qt Quick (QML) companion window for the desktop application."""

import gc
import os
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QUrl, Property, Signal, Slot, Qt
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from controllers.app_controller import AppController
from models.config import TranscriptionConfig
from models.reference_data import LANGUAGES, MODEL_INFO
from models.word import Word
from services.caption_builder import CaptionBuilder
from utils.app_logger import get_logger
from views.native_effects import apply_dark_resize_background, apply_windows_backdrop
from views.subtitle_overlay import SubtitleOverlay
from views.theme import Theme

logger = get_logger(__name__)
MAX_TRANSCRIPT_CHARS = 20_000
CAPTION_TICK_MS = 100
PREVIEW_SOURCE = "Eu achei que ela tava na reunião."
PREVIEW_TRANSLATION = "I thought she was in the meeting."


def _create_tray_icon() -> QIcon:
    """Create a programmatic mint rounded 'S' badge icon."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#64d8b5"))
        painter.drawRoundedRect(4, 4, 56, 56, 16, 16)
        font = QFont("Segoe UI", 34, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor("#0b1814"))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "S")
    finally:
        painter.end()
    return QIcon(pixmap)


class MainWindow(QObject):
    """Native Qt Quick companion window + system tray + transcription orchestration."""

    # Background-thread -> GUI-thread signals
    _words_ready = Signal(list)
    _partial_ready = Signal(list)
    _translation_ready = Signal(int, int, str)
    _load_succeeded = Signal(tuple)
    _load_failed = Signal(str)
    _qwen_test_done = Signal(bool)

    # QML reactive property signals
    stateChanged = Signal()
    statusChanged = Signal()
    captionsChanged = Signal()
    transcriptChanged = Signal()
    studyChanged = Signal()
    qwenChanged = Signal()

    MAX_SESSION_SENTENCES = 200
    MAX_LOOKUP_HISTORY = 100

    def __init__(self):
        super().__init__()
        self._app_icon = _create_tray_icon()

        self.controller = AppController()
        self.overlay = SubtitleOverlay(
            self.controller,
            get_source_lang=self._get_transcription_lang,
        )
        self.overlay.english_toggled.connect(self._on_overlay_english_toggled)
        self.overlay.word_looked_up.connect(self._on_word_looked_up)
        self.overlay.word_saved.connect(self._on_word_saved)
        self.overlay.sidebar_sentence_selected.connect(self.inspectSessionSentence)

        # App state
        self.is_running = False
        self.model_loaded = False
        self._loading = False
        self._pending_start = False
        self._preview_active = False
        self._loaded_config_key: tuple | None = None
        self._config_dirty = False
        self._status_text = "Idle"

        self._captions = CaptionBuilder(min_hold_sec=10.0)
        self._shown_texts: list[str] = []
        self._source_caption = ""
        self._translated_caption = ""
        self._transcript_committed = ""
        self._transcript_partial = ""
        self._transcript_text = ""

        self._language = "pt"
        self._model = "small"
        self._device_id: int | None = None
        self._use_gpu = True
        self._save_wav = False
        self._active_sentence_id: int | None = None
        self._active_sentence_rev: int = 0
        self._session_sentences: list[dict] = []
        self._lookup_history: list[dict] = []
        self._qwen_url = os.environ.get("SUBTITLES_QWEN_URL", "http://127.0.0.1:8080").strip() or "http://127.0.0.1:8080"
        self._qwen_model = os.environ.get("SUBTITLES_QWEN_MODEL", "qwen").strip() or "qwen"
        self._qwen_status = ""
        self._qwen_connected = False

        # Cached reference lists for QML ComboBoxes
        self._languages_list = [{"name": name, "code": code} for name, code in LANGUAGES]
        self._models_list = [
            {"name": name, "label": f"{name} — {desc}"}
            for name, desc in MODEL_INFO.items()
        ]
        raw_devices = self.controller.list_loopback_devices() or []
        self._devices_list = (
            [{"id": dev_id, "name": name} for dev_id, name in raw_devices]
            if raw_devices
            else [{"id": -1, "name": "No loopback device found"}]
        )
        if raw_devices:
            self._device_id = raw_devices[0][0]

        self._caption_timer = QTimer(self)
        self._caption_timer.timeout.connect(self._refresh_overlay)
        self._words_ready.connect(self._on_words_main_thread)
        self._partial_ready.connect(self._on_partial_main_thread)
        self._translation_ready.connect(self._show_translation)
        self._load_succeeded.connect(self._on_load_succeeded)
        self._load_failed.connect(self._on_load_failed)
        self._qwen_test_done.connect(self._on_qwen_test_done)

        # Load native GPU-accelerated QML MainWindow
        qml_dir = Path(__file__).resolve().parent / "qml"
        self._engine = QQmlApplicationEngine(self)
        self._engine.addImportPath(str(qml_dir))
        self._engine.rootContext().setContextProperty("appBridge", self)
        self._engine.load(QUrl.fromLocalFile(str(qml_dir / "MainWindow.qml")))

        roots = self._engine.rootObjects()
        if not roots:
            raise RuntimeError("Failed to load QML MainWindow")
        self._window = roots[0]
        self._window.setIcon(self._app_icon)
        apply_windows_backdrop(self._window, dark=Theme.IS_DARK, mica=False)
        self._resize_bg_filter = apply_dark_resize_background(self._window, "#111318")

        self._tray: QSystemTrayIcon | None = None
        self._tray_menu: QMenu | None = None
        self._tray_listen_action: QAction | None = None
        self._tray_english_action: QAction | None = None
        self._tray_preview_action: QAction | None = None
        self._setup_tray()

    # ==================================================================
    # Window lifecycle
    # ==================================================================

    def show(self):
        self._window.show()

    def close(self):
        self._window.close()

    # ==================================================================
    # QML Properties
    # ==================================================================

    @Property(str, notify=stateChanged)
    def languageName(self):
        for item in self._languages_list:
            if item["code"] == self._language:
                return item["name"]
        return self._language

    @Property("QVariantList", constant=True)
    def languages(self):
        return self._languages_list

    @Property(int, notify=stateChanged)
    def languageIndex(self):
        for idx, item in enumerate(self._languages_list):
            if item["code"] == self._language:
                return idx
        return 0

    @Property("QVariantList", constant=True)
    def models(self):
        return self._models_list

    @Property(int, notify=stateChanged)
    def modelIndex(self):
        for idx, item in enumerate(self._models_list):
            if item["name"] == self._model:
                return idx
        return 0

    @Property("QVariantList", notify=stateChanged)
    def devices(self):
        return self._devices_list

    @Property(int, notify=stateChanged)
    def deviceIndex(self):
        if self._device_id is not None:
            for idx, item in enumerate(self._devices_list):
                if item["id"] == self._device_id:
                    return idx
        return 0

    @Property(str, notify=statusChanged)
    def statusText(self):
        return self._status_text

    @Property(bool, notify=stateChanged)
    def loading(self):
        return self._loading

    @Property(bool, notify=stateChanged)
    def running(self):
        return self.is_running

    @Property(bool, notify=stateChanged)
    def modelLoaded(self):
        return self.model_loaded

    @Property(bool, notify=stateChanged)
    def configDirty(self):
        return self._config_dirty

    @Property(bool, notify=stateChanged)
    def previewing(self):
        return self._preview_active

    @Property(bool, notify=stateChanged)
    def englishEnabled(self):
        return self.controller.is_dual_subtitle_enabled

    @Property(bool, notify=stateChanged)
    def gpuEnabled(self):
        return self._use_gpu

    @Property(bool, notify=stateChanged)
    def saveWav(self):
        return self._save_wav

    @Property(str, notify=captionsChanged)
    def sourceCaption(self):
        return self._source_caption

    @Property(str, notify=captionsChanged)
    def translatedCaption(self):
        return self._translated_caption

    @Property(str, notify=transcriptChanged)
    def transcriptText(self):
        return self._transcript_text

    @Property("QVariantList", notify=studyChanged)
    def sessionSentences(self):
        return self._session_sentences

    @Property("QVariantList", notify=studyChanged)
    def lookupHistory(self):
        return self._lookup_history

    @Property(str, notify=qwenChanged)
    def qwenUrl(self):
        return self._qwen_url

    @Property(str, notify=qwenChanged)
    def qwenModel(self):
        return self._qwen_model

    @Property(str, notify=qwenChanged)
    def qwenStatus(self):
        return self._qwen_status

    @Property(bool, notify=qwenChanged)
    def qwenConnected(self):
        return self._qwen_connected

    # ==================================================================
    # QML Slots (commands & settings)
    # ==================================================================

    @Slot(str, str)
    def applyQwenServer(self, url: str, model: str):
        cleaned_url = (url or "").strip()
        cleaned_model = (model or "qwen").strip() or "qwen"
        if not cleaned_url:
            return
        self._qwen_url = cleaned_url
        self._qwen_model = cleaned_model
        self.controller.configure_qwen_translation(cleaned_url, model=cleaned_model)
        self._qwen_status = "Saved — testing..."
        self.qwenChanged.emit()
        self.testQwenServer(cleaned_url)

    @Slot(str)
    def testQwenServer(self, url: str):
        cleaned_url = (url or self._qwen_url).strip()
        if not cleaned_url:
            return
        self._qwen_url = cleaned_url
        self._qwen_status = "Testing..."
        self.qwenChanged.emit()
        self.controller.test_qwen_connection(
            cleaned_url,
            on_ready=lambda ok: self._qwen_test_done.emit(bool(ok)),
        )

    @Slot(int)
    def inspectSessionSentence(self, sentence_id: int):
        """Display a past Dialogue sentence on the floating overlay for word lookup."""
        for item in self._session_sentences:
            if item.get("id") == sentence_id:
                source = (item.get("source") or "").strip()
                if not source:
                    return
                tokens = source.split()
                words = [
                    Word(tok, idx * 0.3, (idx + 1) * 0.3, confidence=0.95)
                    for idx, tok in enumerate(tokens)
                ]
                translation = (item.get("translation") or "").strip()
                self._captions.clear()
                self._captions.add_final(words)
                self._shown_texts = [w.text for w in words]
                self.overlay.set_translation_visible(bool(translation) or self.controller.is_dual_subtitle_enabled)
                self.overlay.push_words(words)
                self.overlay.push_translation(translation)
                self.overlay.show()
                self._source_caption = source
                self._translated_caption = translation
                self.captionsChanged.emit()
                return

    @Slot(str)
    def setLanguage(self, language: str):
        self._language = language
        self._on_config_changed()
        self.stateChanged.emit()

    @Slot(str)
    def setModel(self, model: str):
        self._model = model
        self._on_config_changed()
        self.stateChanged.emit()

    @Slot(int)
    def setDevice(self, device_id: int):
        self._device_id = device_id
        self._on_config_changed()
        self.stateChanged.emit()

    @Slot(bool)
    def setGpuEnabled(self, enabled: bool):
        self._use_gpu = bool(enabled)
        self._on_config_changed()
        self.stateChanged.emit()

    @Slot(bool)
    def setSaveWav(self, enabled: bool):
        self._save_wav = bool(enabled)
        self.stateChanged.emit()

    @Slot(bool)
    def setEnglishEnabled(self, enabled: bool):
        self.set_dual_subtitles(bool(enabled))
        self.stateChanged.emit()

    @Slot()
    def start(self):
        self.start_from_frontend()

    @Slot()
    def stop(self):
        self.stop_from_frontend()

    @Slot()
    def clear(self):
        self.clear_from_frontend()

    @Slot()
    def loadModel(self):
        self.load_from_frontend()

    @Slot()
    def unloadModel(self):
        self.unload_from_frontend()

    @Slot()
    def previewOverlay(self):
        self.preview_overlay()

    @Slot()
    def toggleStudySidebar(self):
        self.overlay.set_sidebar_sentences(self._session_sentences)
        self.overlay.toggleStudySidebar()

    @Slot()
    def handleWindowClosing(self):
        try:
            self._stop_controller()
            self._cleanup_tray()
            self.overlay.close()
            if self._resize_bg_filter is not None:
                app = QApplication.instance()
                if app is not None:
                    app.removeNativeEventFilter(self._resize_bg_filter)
                self._resize_bg_filter = None
        except Exception:
            logger.exception("Error while closing application")

    def shutdown(self):
        """Release QML engines cleanly before Python tears down bridge objects."""
        self.handleWindowClosing()
        if getattr(self, "_engine", None) is not None:
            self._window = None
            engine = self._engine
            self._engine = None
            engine.setParent(None)
            del engine

    # ==================================================================
    # Frontend & tray commands
    # ==================================================================

    def set_dual_subtitles(self, enabled: bool):
        self.controller.set_dual_subtitle(enabled)
        self.overlay.set_translation_visible(enabled)
        if not enabled and not self._preview_active:
            self.overlay.push_translation("")
        self._sync_tray_state()

    def start_from_frontend(self):
        if self.is_running or self._loading:
            return
        if self._preview_active:
            self._set_preview(False)
        if not self.model_loaded or self._config_dirty:
            self._start_model_load(auto_start=True)
            return
        self._begin_listening()

    def stop_from_frontend(self):
        if not self.is_running:
            return
        try:
            self._set_status("Stopping...")
            self.controller.stop_live_background(save_wav=self._save_wav)
            self.is_running = False
            self._caption_timer.stop()
            self.overlay.hide()
            self._config_dirty = self._is_config_dirty()
            self._set_status("Settings changed" if self._config_dirty else "Ready")
            self.stateChanged.emit()
        except Exception:
            logger.exception("Failed to stop live transcription")

    def clear_from_frontend(self):
        self._preview_active = False
        self._transcript_committed = ""
        self._transcript_partial = ""
        self._transcript_text = ""
        self._source_caption = ""
        self._translated_caption = ""
        self._active_sentence_id: int | None = None
        self._active_sentence_rev: int = 0
        self._session_sentences = []
        self._lookup_history = []
        self._captions.clear()
        self._shown_texts = []
        self.controller.reset_context_session()
        self.overlay.clear()
        self.overlay.set_sidebar_sentences([])
        self.transcriptChanged.emit()
        self.captionsChanged.emit()
        self.studyChanged.emit()
        self._sync_tray_state()
        self.stateChanged.emit()

    def unload_from_frontend(self):
        if self.is_running:
            self._set_status("Stop listening before unloading")
            return
        if self._loading:
            return
        try:
            self.controller.unload_transcription()
            self.model_loaded = False
            self._loaded_config_key = None
            self._config_dirty = False
            gc.collect()
            self._set_status("Idle")
            self.stateChanged.emit()
        except Exception:
            logger.exception("Failed to unload transcription model")

    def load_from_frontend(self):
        if self.is_running:
            self._set_status("Stop listening before loading")
            return
        if self._loading:
            return
        self._start_model_load(auto_start=False)

    def preview_overlay(self):
        if self.is_running:
            self.overlay.show()
            return
        self._set_preview(not self._preview_active)
        self.stateChanged.emit()

    # ==================================================================
    # Async model loading & config tracking
    # ==================================================================

    def _is_config_dirty(self) -> bool:
        if not self.model_loaded or self._loaded_config_key is None:
            return False
        loaded_model, loaded_device, loaded_gpu, loaded_lang = self._loaded_config_key
        if (
            self._model != loaded_model
            or self._use_gpu != loaded_gpu
            or self._language != loaded_lang
        ):
            return True
        if self._device_id is not None and self._device_id != loaded_device:
            return True
        return False

    def _on_config_changed(self):
        self._config_dirty = self._is_config_dirty()
        if self._loading:
            return
        if self.is_running and self._config_dirty:
            self._set_status("Listening (restart to apply)")
        elif self.is_running:
            self._set_status("Listening")
        elif self._config_dirty:
            self._set_status("Settings changed")
        elif self.model_loaded:
            self._set_status("Ready")

    def _start_model_load(self, auto_start: bool = False):
        if self._loading:
            if auto_start:
                self._pending_start = True
            return

        devices = self.controller.list_loopback_devices()
        if not devices:
            self._set_status("No loopback audio device found")
            self.stateChanged.emit()
            return

        device_id = self._device_id if self._device_id is not None else devices[0][0]
        config = TranscriptionConfig(
            model_size=self._model,
            device_id=device_id,
            use_gpu=self._use_gpu,
            language=self._language,
        )
        config_key = (self._model, device_id, self._use_gpu, self._language)
        need_unload = self.model_loaded

        self._loading = True
        self._pending_start = auto_start
        self._set_status("Loading model...")
        self.stateChanged.emit()

        thread = threading.Thread(
            target=self._load_model_worker,
            args=(config, config_key, need_unload),
            daemon=True,
            name="ModelLoadThread",
        )
        thread.start()

    def _load_model_worker(self, config: TranscriptionConfig, config_key: tuple, need_unload: bool):
        try:
            if need_unload:
                self.controller.unload_transcription()
                gc.collect()
            self.controller.load_transcription(config)
            self._load_succeeded.emit(config_key)
        except Exception:
            logger.exception("Failed to load transcription model")
            self._load_failed.emit("Model could not be loaded")

    def _on_load_succeeded(self, config_key: tuple):
        try:
            self._loading = False
            self.model_loaded = True
            self._loaded_config_key = config_key
            self._config_dirty = self._is_config_dirty()
            auto_start = self._pending_start
            self._pending_start = False

            if auto_start and not self.is_running:
                if self._config_dirty:
                    self._start_model_load(auto_start=True)
                    return
                self._begin_listening()
                return

            self._set_status("Settings changed" if self._config_dirty else "Ready")
            self.stateChanged.emit()
        except Exception:
            logger.exception("Error handling model load success")

    def _on_load_failed(self, message: str):
        try:
            self._loading = False
            self._pending_start = False
            self.model_loaded = False
            self._loaded_config_key = None
            self._config_dirty = False
            self._set_status(message)
            self.stateChanged.emit()
        except Exception:
            logger.exception("Error handling model load failure")

    def _begin_listening(self):
        try:
            self.is_running = True
            self._active_sentence_id = None
            self._active_sentence_rev = 0
            self.controller.reset_context_session()
            self._set_status("Listening")
            self.stateChanged.emit()
            self.overlay.set_translation_visible(self.controller.is_dual_subtitle_enabled)
            self.overlay.show()
            self._caption_timer.start(CAPTION_TICK_MS)
            self.controller.start_live_background(
                on_words_callback=self._on_words,
                on_partial_callback=self._on_partial,
            )
        except Exception:
            logger.exception("Failed to start live transcription")
            self.is_running = False
            self._caption_timer.stop()
            self.overlay.hide()
            self._set_status("Failed to start listening")
            self.stateChanged.emit()

    # ==================================================================
    # System tray integration
    # ==================================================================

    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.info("System tray unavailable; skipping tray icon setup")
            return

        tray = QSystemTrayIcon(self._app_icon, self)
        tray.setToolTip("Subtitles to Anki")

        menu = QMenu()
        show_action = QAction("Show / Hide", menu)
        show_action.triggered.connect(self._toggle_window_visibility)
        menu.addAction(show_action)

        listen_action = QAction("Start Listening", menu)
        listen_action.triggered.connect(self._toggle_listening)
        menu.addAction(listen_action)

        english_action = QAction("Show English", menu)
        english_action.setCheckable(True)
        english_action.setChecked(self.controller.is_dual_subtitle_enabled)
        english_action.toggled.connect(self._on_tray_english_toggled)
        menu.addAction(english_action)

        preview_action = QAction("Preview Overlay", menu)
        preview_action.setCheckable(True)
        preview_action.setChecked(False)
        preview_action.triggered.connect(self.preview_overlay)
        menu.addAction(preview_action)

        menu.addSeparator()
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(quit_action)

        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()

        self._tray = tray
        self._tray_menu = menu
        self._tray_listen_action = listen_action
        self._tray_english_action = english_action
        self._tray_preview_action = preview_action

    def _sync_tray_state(self):
        if self._tray_listen_action is not None:
            if self._loading:
                self._tray_listen_action.setText("Loading Model...")
                self._tray_listen_action.setEnabled(False)
            elif self.is_running:
                self._tray_listen_action.setText("Stop Listening")
                self._tray_listen_action.setEnabled(True)
            else:
                self._tray_listen_action.setText("Start Listening")
                self._tray_listen_action.setEnabled(True)

        if self._tray_english_action is not None:
            self._tray_english_action.blockSignals(True)
            self._tray_english_action.setChecked(self.controller.is_dual_subtitle_enabled)
            self._tray_english_action.blockSignals(False)

        if self._tray_preview_action is not None:
            self._tray_preview_action.blockSignals(True)
            self._tray_preview_action.setChecked(self._preview_active)
            self._tray_preview_action.setEnabled(not self.is_running)
            self._tray_preview_action.blockSignals(False)

    def _on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._toggle_window_visibility()

    def _toggle_window_visibility(self):
        if self._window.isVisible() and self._window.isActive():
            self._window.hide()
        else:
            self._window.showNormal()
            self._window.raise_()
            self._window.requestActivate()

    def _toggle_listening(self):
        if self.is_running:
            self.stop_from_frontend()
        else:
            self.start_from_frontend()

    def _on_tray_english_toggled(self, checked: bool):
        try:
            self.set_dual_subtitles(bool(checked))
            self.stateChanged.emit()
        except Exception:
            logger.exception("Failed to toggle English subtitles from tray")

    def _on_overlay_english_toggled(self, enabled: bool):
        try:
            self.set_dual_subtitles(bool(enabled))
            self.stateChanged.emit()
        except Exception:
            logger.exception("Failed to sync English toggle from overlay")

    def _quit_app(self):
        try:
            self._stop_controller()
            self._cleanup_tray()
            self.overlay.close()
        except Exception:
            logger.exception("Error while quitting application")
        finally:
            app = QApplication.instance()
            if app is not None:
                app.quit()

    def _cleanup_tray(self):
        if self._tray is not None:
            self._tray.hide()
            self._tray.deleteLater()
            self._tray = None

    # ==================================================================
    # Overlay, captions & transcript updates
    # ==================================================================

    def _set_preview(self, active: bool):
        self._preview_active = active
        if active:
            tokens = PREVIEW_SOURCE.split()
            sample_words = [
                Word(tok, idx * 0.35, (idx + 1) * 0.35, confidence=0.95)
                for idx, tok in enumerate(tokens)
            ]
            self.overlay.set_translation_visible(True)
            self.overlay.push_words(sample_words)
            self.overlay.push_translation(PREVIEW_TRANSLATION)
            self.overlay.show()
            self._source_caption = PREVIEW_SOURCE
            self._translated_caption = PREVIEW_TRANSLATION
        else:
            self.overlay.clear()
            self.overlay.set_translation_visible(self.controller.is_dual_subtitle_enabled)
            self.overlay.hide()
            self._source_caption = ""
            self._translated_caption = ""
        self.captionsChanged.emit()
        self._sync_tray_state()

    def _set_status(self, text: str):
        self._status_text = text
        self.statusChanged.emit()
        self._sync_tray_state()

    def _get_transcription_lang(self) -> str:
        return self._language

    def _on_words(self, words):
        self._words_ready.emit(words)

    def _on_partial(self, words):
        self._partial_ready.emit(words)

    def _on_partial_main_thread(self, words):
        try:
            partial = " ".join(word.text for word in words if word.text.strip())
            self._transcript_partial = partial
            self._refresh_transcript()
            self._captions.set_partial(words)
            self._refresh_overlay()
        except Exception:
            logger.exception("Failed to show partial words")

    def _refresh_overlay(self):
        shown = self._captions.visible(hold=self.overlay.is_interacting)
        texts = [word.text for word in shown]
        if texts != self._shown_texts:
            self._shown_texts = texts
            self.overlay.push_words(list(shown))
            self._source_caption = " ".join(texts)
            self.captionsChanged.emit()
        if not shown or not self._captions.shows_committed_caption:
            self.overlay.push_translation("")

    def _on_words_main_thread(self, words):
        try:
            new_words = [word for word in words if word.text.strip()]
            if not new_words:
                return
            self._transcript_committed += " " + " ".join(word.text for word in new_words)
            self._transcript_partial = ""
            self._refresh_transcript()
            restarted = self._captions.add_final(new_words)
            self._refresh_overlay()
            if restarted:
                self.overlay.push_translation("")
                self._translated_caption = ""
                self.captionsChanged.emit()
            caption = self._captions.committed_text()
            if caption:
                sid, rev = self.controller.record_committed_caption(
                    caption,
                    words=list(self._captions.visible()),
                    restarted=restarted,
                )
                self._active_sentence_id = sid
                self._active_sentence_rev = rev
                start_sec = new_words[0].startTime if new_words else 0.0
                self._upsert_session_sentence(sid, rev, caption, start_sec)
                if self.controller.is_dual_subtitle_enabled:
                    self.overlay.push_translation("Translating...")
                    self.controller.translate_committed_sentence(
                        sid,
                        rev,
                        self._get_transcription_lang(),
                        callback=lambda s, r, translated: self._translation_ready.emit(s, r, translated),
                    )
        except Exception:
            logger.exception("Failed to process transcribed words")

    def _show_translation(self, sentence_id: int, revision: int, translated: str):
        try:
            accepted = self.controller.accept_sentence_translation(sentence_id, revision, translated)
            if accepted:
                self._update_session_sentence_translation(sentence_id, translated)
            if (
                sentence_id == self._active_sentence_id
                and revision == self._active_sentence_rev
                and self._captions.shows_committed_caption
            ):
                self.overlay.push_translation(translated)
                self._translated_caption = translated
                self.captionsChanged.emit()
        except Exception:
            logger.exception("Failed to render subtitle translation")

    def _on_qwen_test_done(self, ok: bool):
        self._qwen_connected = bool(ok)
        self._qwen_status = "Connected" if ok else "Offline (fallback active)"
        self.qwenChanged.emit()

    def _upsert_session_sentence(self, sentence_id: int, revision: int, text: str, start_sec: float):
        mins = int(max(0.0, start_sec) // 60)
        secs = int(max(0.0, start_sec) % 60)
        ts = f"{mins:02d}:{secs:02d}"
        for item in reversed(self._session_sentences):
            if item["id"] == sentence_id:
                item["rev"] = revision
                item["source"] = text
                item["translation"] = ""
                self.studyChanged.emit()
                return
        self._session_sentences.append({
            "id": sentence_id,
            "rev": revision,
            "time": ts,
            "source": text,
            "translation": "",
        })
        if len(self._session_sentences) > self.MAX_SESSION_SENTENCES:
            self._session_sentences = self._session_sentences[-self.MAX_SESSION_SENTENCES :]
        self.overlay.set_sidebar_sentences(self._session_sentences)
        self.studyChanged.emit()

    def _update_session_sentence_translation(self, sentence_id: int, translated: str):
        for item in reversed(self._session_sentences):
            if item["id"] == sentence_id:
                item["translation"] = translated
                self.overlay.set_sidebar_sentences(self._session_sentences)
                self.studyChanged.emit()
                return

    def _on_word_looked_up(self, entry: dict):
        try:
            wid = entry.get("wordId")
            word = (entry.get("word") or "").strip()
            if not word:
                return
            self._lookup_history = [
                h for h in self._lookup_history
                if not (h.get("wordId") == wid and h.get("word") == word)
            ]
            self._lookup_history.insert(0, {
                "wordId": wid,
                "word": word,
                "meaning": entry.get("meaning", ""),
                "sentence": entry.get("sentence", ""),
                "saved": bool(entry.get("saved", False)),
            })
            if len(self._lookup_history) > self.MAX_LOOKUP_HISTORY:
                self._lookup_history = self._lookup_history[: self.MAX_LOOKUP_HISTORY]
            self.studyChanged.emit()
        except Exception:
            logger.exception("Failed recording lookup history")

    def _on_word_saved(self, word_id: int):
        changed = False
        for item in self._lookup_history:
            if item.get("wordId") == word_id:
                item["saved"] = True
                changed = True
        if changed:
            self.studyChanged.emit()

    def _refresh_transcript(self):
        text = (self._transcript_committed + " " + self._transcript_partial).strip()
        self._transcript_text = text[-MAX_TRANSCRIPT_CHARS:]
        self.transcriptChanged.emit()

    def _stop_controller(self):
        if self.is_running:
            self.is_running = False
            self._caption_timer.stop()
            self.controller.stop_live_background(save_wav=self._save_wav)