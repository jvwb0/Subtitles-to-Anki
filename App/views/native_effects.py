# views/native_effects.py
"""
Best-effort native Windows visual effects (Mica/Acrylic backdrop, dark title bar).
No-ops silently on non-Windows or older Windows builds — this is cosmetic only,
never required for the app to function.
"""

import ctypes
from ctypes import wintypes
import sys

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QApplication

from utils.app_logger import get_logger

logger = get_logger(__name__)

_DWMWA_USE_IMMERSIVE_DARK_MODE = 20
_DWMWA_SYSTEMBACKDROP_TYPE = 38
_DWMSBT_MAINWINDOW = 2  # Mica
_GCLP_HBRBACKGROUND = -10
_WM_ERASEBKGND = 0x0014

# Keep created GDI brushes alive for the process lifetime so Win32 class/fill
# calls never reference a freed handle.
_DARK_BRUSHES: dict[int, int] = {}


def _get_solid_brush(r: int, g: int, b: int) -> int:
    colorref = (b << 16) | (g << 8) | r
    brush = _DARK_BRUSHES.get(colorref)
    if brush:
        return brush
    gdi32 = ctypes.windll.gdi32
    gdi32.CreateSolidBrush.argtypes = [wintypes.COLORREF]
    gdi32.CreateSolidBrush.restype = ctypes.c_void_p
    brush = gdi32.CreateSolidBrush(colorref)
    if not brush:
        raise OSError("CreateSolidBrush failed")
    _DARK_BRUSHES[colorref] = brush
    return brush


class _DarkEraseFilter(QAbstractNativeEventFilter):
    """Paints WM_ERASEBKGND with the app background brush so DWM/Win32 never
    flashes a white redirection surface behind a GPU swapchain during resize."""

    def __init__(self, hwnd: int, brush: int):
        super().__init__()
        self._hwnd = hwnd
        self._brush = brush
        self._user32 = ctypes.windll.user32
        self._user32.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
        self._user32.GetClientRect.restype = wintypes.BOOL
        self._user32.FillRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT), ctypes.c_void_p]
        self._user32.FillRect.restype = ctypes.c_int

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.hWnd == self._hwnd and msg.message == _WM_ERASEBKGND:
                hdc = msg.wParam
                if hdc:
                    rect = wintypes.RECT()
                    if self._user32.GetClientRect(ctypes.c_void_p(self._hwnd), ctypes.byref(rect)):
                        self._user32.FillRect(
                            ctypes.c_void_p(hdc),
                            ctypes.byref(rect),
                            ctypes.c_void_p(self._brush),
                        )
                return True, 1
        return False, 0


def apply_dark_resize_background(widget, hex_color: str = "#111318"):
    """Replace the Win32 window-class background brush and WM_ERASEBKGND paint
    with a solid dark brush matching the QML background, eliminating white
    flicker boxes when resizing GPU-rendered windows on Windows."""
    if sys.platform != "win32":
        return None

    try:
        clean = hex_color.lstrip("#")
        r, g, b = int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)
        brush = _get_solid_brush(r, g, b)
        hwnd = int(widget.winId())

        user32 = ctypes.windll.user32
        set_class = getattr(user32, "SetClassLongPtrW", user32.SetClassLongW)
        set_class.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
        set_class.restype = ctypes.c_void_p
        set_class(ctypes.c_void_p(hwnd), _GCLP_HBRBACKGROUND, ctypes.c_void_p(brush))

        app = QApplication.instance()
        if app is not None:
            event_filter = _DarkEraseFilter(hwnd, brush)
            app.installNativeEventFilter(event_filter)
            return event_filter
    except Exception:
        logger.warning("Could not apply dark resize background (non-fatal)", exc_info=True)
    return None


def _dwm_set_window_attribute(hwnd: int, attribute: int, value: int) -> None:
    """Thin, explicitly-typed wrapper around DwmSetWindowAttribute.

    ctypes calls into WinAPI without explicit argtypes/restype rely on
    default int marshaling, which is usually fine here but is the kind of
    thing that can corrupt the stack (hard native crash, no Python
    traceback) if it ever mismatches — declaring the signature explicitly
    removes that risk category entirely.
    """
    dwmapi = ctypes.windll.dwmapi
    dwmapi.DwmSetWindowAttribute.argtypes = [
        ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
    ]
    dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long

    c_value = ctypes.c_int(value)
    result = dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(hwnd), attribute, ctypes.byref(c_value), ctypes.sizeof(c_value)
    )
    if result != 0:
        raise OSError(f"DwmSetWindowAttribute({attribute}) failed, HRESULT={result:#x}")


def apply_windows_backdrop(widget, dark: bool, mica: bool = True):
    """Apply the Windows 11 dark/light title bar (and optional Mica backdrop) to a
    top-level window/widget. Safe to call on any platform/OS version — silently does
    nothing if unsupported (Windows 11 22621+ required for Mica)."""
    if sys.platform != "win32":
        return

    hwnd = int(widget.winId())

    try:
        _dwm_set_window_attribute(hwnd, _DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if dark else 0)
    except Exception:
        logger.warning("Could not set dark title bar (non-fatal)", exc_info=True)

    if not mica:
        return

    try:
        _dwm_set_window_attribute(hwnd, _DWMWA_SYSTEMBACKDROP_TYPE, _DWMSBT_MAINWINDOW)
    except Exception:
        logger.warning("Could not set Mica backdrop — likely pre-Win11 22621 (non-fatal)", exc_info=True)
