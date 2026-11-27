"""Modern HTML/CSS/JavaScript companion window for the desktop application."""

import gc
import json
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QMainWindow

from controllers.app_controller import AppController
from models.config import TranscriptionConfig
from models.reference_data import LANGUAGES, MODEL_INFO
from services.audio_device_service import AudioDeviceService
from services.caption_builder import CaptionBuilder
from utils.app_logger import get_logger
from views.native_effects import apply_windows_backdrop
from views.subtitle_overlay import SubtitleOverlay
from views.theme import Theme

logger = get_logger(__name__)
MAX_TRANSCRIPT_CHARS = 20_000
CAPTION_TICK_MS = 100


class MainBridge(QObject):
    status_changed = Signal(str)
    captions_changed = Signal(str)
    translation_changed = Signal(str)
    transcript_changed = Signal(str)
    snapshot_changed = Signal(str)

    def __init__(self, window):
        super().__init__()
        self.window = window

    @Slot(result=str)
    def snapshot(self):
        return json.dumps(self.window.snapshot())

    @Slot(str)
    def update_setting(self, payload):
        try:
            data = json.loads(payload)
            if "translation" in data:
                self.window.set_dual_subtitles(bool(data["translation"]))
            if "language" in data:
                self.window.set_language(str(data["language"]))
            if "model" in data:
                self.window.set_model(str(data["model"]))
            if "device" in data:
                self.window.set_device(int(data["device"]))
            if "gpu" in data:
                self.window.set_gpu(bool(data["gpu"]))
            if "save_wav" in data:
                self.window.set_save_wav(bool(data["save_wav"]))
            self.window.bridge.snapshot_changed.emit(json.dumps(self.window.snapshot()))
        except Exception:
            logger.exception("Failed to apply frontend setting")

    @Slot(int, int)
    def resize(self, width, height):
        self.window.resize(width, height)

    @Slot()
    def start(self):
        self.window.start_from_frontend()

    @Slot()
    def stop(self):
        self.window.stop_from_frontend()

    @Slot()
    def clear(self):
        self.window.clear_from_frontend()

    @Slot()
    def unload(self):
        self.window.unload_from_frontend()

    @Slot()
    def load(self):
        self.window.load_from_frontend()

    @Slot(str)
    def open_url(self, url):
        QDesktopServices.openUrl(url)


class MainWindow(QMainWindow):
    _words_ready = Signal(list)
    _partial_ready = Signal(list)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Subtitles to Anki")
        self.resize(400, 520)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.controller = AppController()
        self.overlay = SubtitleOverlay(
            self.controller,
            get_source_lang=self._get_transcription_lang,
        )

        self.is_running = False
        self.model_loaded = False
        self._captions = CaptionBuilder()
        self._shown_texts = []
        self._transcript_committed = ""
        self._transcript_partial = ""
        self._language = "pt"
        self._model = "small"
        self._device_id = None
        self._use_gpu = True
        self._save_wav = False

        self._caption_timer = QTimer(self)
        self._caption_timer.timeout.connect(self._refresh_overlay)
        self._words_ready.connect(self._on_words_main_thread)
        self._partial_ready.connect(self._on_partial_main_thread)

        self.bridge = MainBridge(self)
        self.web = QWebEngineView()
        self.web.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.web.page().javaScriptConsoleMessage = self._web_console_message

        self.channel = QWebChannel(self.web.page())
        self.channel.registerObject("bridge", self.bridge)
        self.web.page().setWebChannel(self.channel)

        self.setCentralWidget(self.web)
        html = Path(__file__).resolve().parent / "web" / "main.html"
        self.web.setUrl(html.as_uri())

        apply_windows_backdrop(self, dark=Theme.IS_DARK)

    def _web_console_message(self, level, message, line, source):
        if "Qt WebChannel" in message or "bridge" in message.lower() or "error" in message.lower():
            logger.error(
                "Frontend console: %s (line %s, %s)",
                message,
                line,
                source,
            )

    def snapshot(self):
        devices = AudioDeviceService.list_loopback_devices()
        if not devices:
            devices = []
        return {
            "status": "Listening" if self.is_running else ("Ready" if self.model_loaded else "Idle"),
            "language": self._language,
            "languages": [{"name": name, "code": code} for name, code in LANGUAGES],
            "models": [{"name": name, "description": description} for name, description in MODEL_INFO.items()],
            "devices": [{"id": device_id, "name": name} for device_id, name in devices],
            "model_loaded": self.model_loaded,
            "model": self._model,
            "device": self._device_id,
            "running": self.is_running,
            "english": self.controller.is_dual_subtitle_enabled,
            "gpu": self._use_gpu,
            "save_wav": self._save_wav,
        }

    def set_language(self, language):
        self._language = language

    def set_model(self, model):
        self._model = model

    def set_device(self, device_id):
        self._device_id = device_id

    def set_gpu(self, enabled):
        self._use_gpu = enabled

    def set_save_wav(self, enabled):
        self._save_wav = enabled

    def _get_transcription_lang(self):
        return self._language

    def set_dual_subtitles(self, enabled):
        self.controller.set_dual_subtitle(enabled)
        self.overlay.set_translation_visible(enabled)
        if not enabled:
            self.overlay.push_translation("")

    def start_from_frontend(self):
        if self.is_running:
            return
        if not self.model_loaded:
            self._load_default_model()
        if not self.model_loaded:
            return

        self.is_running = True
        self.status_label_text = "Listening"
        self.bridge.status_changed.emit("Listening")
        self.bridge.snapshot_changed.emit(json.dumps(self.snapshot()))
        self.overlay.show()
        self._caption_timer.start(CAPTION_TICK_MS)
        self.controller.start_live_background(
            on_words_callback=self._on_words,
            on_partial_callback=self._on_partial,
        )

    def stop_from_frontend(self):
        if not self.is_running:
            return
        self.bridge.status_changed.emit("Stopping")
        self.controller.stop_live_background(save_wav=self._save_wav)
        self.is_running = False
        self._caption_timer.stop()
        self.overlay.hide()
        self.bridge.status_changed.emit("Ready")
        self.bridge.snapshot_changed.emit(json.dumps(self.snapshot()))

    def clear_from_frontend(self):
        self._transcript_committed = ""
        self._transcript_partial = ""
        self._captions.clear()
        self._shown_texts = []
        self.overlay.clear()
        self.bridge.transcript_changed.emit("")
        self.bridge.captions_changed.emit("")

    def unload_from_frontend(self):
        if self.is_running:
            self.bridge.status_changed.emit("Stop listening before unloading")
            return
        self.controller.unload_transcription()
        self.model_loaded = False
        gc.collect()
        self.bridge.status_changed.emit("Idle")
        self.bridge.snapshot_changed.emit(json.dumps(self.snapshot()))

    def load_from_frontend(self):
        if self.is_running:
            self.bridge.status_changed.emit("Stop listening before loading")
            return
        self._load_default_model()

    def _load_default_model(self):
        devices = AudioDeviceService.list_loopback_devices()
        if not devices:
            self.bridge.status_changed.emit("No loopback audio device found")
            return

        device_id = self._device_id
        if device_id is None:
            device_id = devices[0][0]
        config = TranscriptionConfig(
            model_size=self._model,
            device_id=device_id,
            use_gpu=self._use_gpu,
            language=self._language,
        )
        self.bridge.status_changed.emit("Loading model")
        try:
            self.controller.load_transcription(config)
            self.model_loaded = True
            self.bridge.status_changed.emit("Ready")
            self.bridge.snapshot_changed.emit(json.dumps(self.snapshot()))
        except Exception:
            logger.exception("Failed to load transcription model")
            self.bridge.status_changed.emit("Model could not be loaded")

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
        shown = self._captions.visible()
        texts = [word.text for word in shown]
        if texts != self._shown_texts:
            self._shown_texts = texts
            self.overlay.push_words(list(shown))
            self.bridge.captions_changed.emit(" ".join(texts))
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
            if self.controller.is_dual_subtitle_enabled:
                caption = self._captions.committed_text()
                self.overlay.push_translation("Translating...")
                self.controller.translate_subtitle(
                    caption,
                    self._get_transcription_lang(),
                    callback=lambda translated: self._show_translation(caption, translated),
                )
        except Exception:
            logger.exception("Failed to process transcribed words")

    def _show_translation(self, caption, translated):
        if (
            caption == self._captions.committed_text()
            and self._captions.shows_committed_caption
        ):
            self.overlay.push_translation(translated)
            self.bridge.translation_changed.emit(translated)

    def _refresh_transcript(self):
        text = (self._transcript_committed + " " + self._transcript_partial).strip()
        text = text[-MAX_TRANSCRIPT_CHARS:]
        self.bridge.transcript_changed.emit(text)

    def closeEvent(self, event):
        try:
            self._stop_controller()
        finally:
            super().closeEvent(event)

    def _stop_controller(self):
        if self.is_running:
            self.is_running = False
            self._caption_timer.stop()
            self.controller.stop_live_background(save_wav=False)

