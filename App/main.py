import sys

import ctranslate2
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from utils.app_logger import setup_logging, get_logger
from views.main_window import MainWindow
from views.theme import Theme

setup_logging()
logger = get_logger(__name__)


def main():
    gpu_count = ctranslate2.get_cuda_device_count()
    logger.info("CUDA available: %s (%d device(s))", gpu_count > 0, gpu_count)

    QQuickStyle.setStyle("Basic")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(Theme.stylesheet())

    try:
        window = MainWindow()
        app.aboutToQuit.connect(window.shutdown)
        window.show()
    except Exception:
        logger.critical("Fatal error during startup", exc_info=True)
        raise

    exit_code = app.exec()
    window.shutdown()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
