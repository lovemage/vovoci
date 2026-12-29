from __future__ import annotations

import logging
import os
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from .base import PlatformAdapter, TrayHandle

try:
    import keyboard  # type: ignore
except Exception:
    keyboard = None

try:
    import pystray  # type: ignore
except Exception:
    pystray = None


_VIRTUAL_KEYS = {
    "left shift": 0xA0,
    "right shift": 0xA1,
    "left ctrl": 0xA2,
    "right ctrl": 0xA3,
    "left alt": 0xA4,
    "right alt": 0xA5,
    "end": 0x23,
    "left": 0x25,
    "right": 0x27,
}
_SHOW_WINDOW_EVENT = "Local\\VOVOCI_SHOW_WINDOW"


def _is_key_down(virtual_key: int) -> bool:
    import ctypes

    return bool(ctypes.windll.user32.GetAsyncKeyState(virtual_key) & 0x8000)


class _HotkeyWatcher:
    """Watch one key by reading its state.

    Windows silently removes low-level keyboard hooks when the app is busy, which left the
    hotkey dead until a restart. Reading the key state cannot be removed, and it tells the
    left and right modifier keys apart.
    """

    POLL_SECONDS = 0.012

    def __init__(self, virtual_key: int, on_press: Callable, on_release: Callable) -> None:
        self._virtual_key = virtual_key
        self._on_press = on_press
        self._on_release = on_release
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="vovoci-hotkey", daemon=True)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self._stop.set()

    def alive(self) -> bool:
        return self.thread.is_alive() and not self._stop.is_set()

    def _run(self) -> None:
        was_down = _is_key_down(self._virtual_key)
        while not self._stop.wait(self.POLL_SECONDS):
            is_down = _is_key_down(self._virtual_key)
            if is_down == was_down:
                continue
            was_down = is_down
            try:
                (self._on_press if is_down else self._on_release)(None)
            except Exception:
                logging.getLogger("vovoci").exception("Hotkey callback failed")


class WindowsPlatformAdapter(PlatformAdapter):
    _show_window_event = None

    def hotkeys_available(self) -> bool:
        return True

    def hotkey_needs_refresh(self) -> bool:
        return False

    def register_hotkeys(
        self,
        main_hotkey: str,
        on_press: Callable[[object | None], None],
        on_release: Callable[[object | None], None],
    ) -> Any:
        virtual_key = _VIRTUAL_KEYS.get(main_hotkey)
        if virtual_key is None:
            return None
        watcher = _HotkeyWatcher(virtual_key, on_press, on_release)
        watcher.start()
        return watcher

    def unregister_hotkeys(self, binding: Any) -> None:
        if binding is not None:
            binding.stop()

    def hotkey_binding_alive(self, binding: Any) -> bool:
        return binding is not None and binding.alive()

    def set_dark_title_bar(self, hwnd: int, dark: bool) -> None:
        try:
            import ctypes

            use_immersive_dark_mode = 20
            value = ctypes.c_int(int(dark))
            top = self.get_top_level_window_handle(hwnd)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(top), use_immersive_dark_mode, ctypes.byref(value), ctypes.sizeof(value)
            )
        except Exception:
            pass

    def second_launch_requested(self) -> bool:
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32")
            if self._show_window_event is None:
                kernel32.CreateEventW.restype = ctypes.c_void_p
                self._show_window_event = kernel32.CreateEventW(None, False, False, _SHOW_WINDOW_EVENT)
            wait_object_0 = 0
            return kernel32.WaitForSingleObject(ctypes.c_void_p(self._show_window_event), 0) == wait_object_0
        except Exception:
            return False

    def request_running_window(self) -> bool:
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.OpenEventW.restype = ctypes.c_void_p
            event_modify_state = 0x0002
            handle = kernel32.OpenEventW(event_modify_state, False, _SHOW_WINDOW_EVENT)
            if not handle:
                return False
            # Let the running instance take the foreground.
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
            done = bool(kernel32.SetEvent(ctypes.c_void_p(handle)))
            kernel32.CloseHandle(ctypes.c_void_p(handle))
            return done
        except Exception:
            return False

    def is_modifier_pressed(self, modifier_hotkey: str) -> bool:
        virtual_key = _VIRTUAL_KEYS.get(modifier_hotkey)
        return virtual_key is not None and _is_key_down(virtual_key)

    def paste_to_active_app(self, text: str, root: Any, target_hwnd: int = 0) -> bool:
        try:
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update_idletasks()
        except Exception:
            return False

        if target_hwnd and keyboard is not None:
            try:
                import ctypes

                ctypes.windll.user32.SetForegroundWindow(int(target_hwnd))
                time.sleep(0.05)
                keyboard.send("ctrl+v")
                return True
            except Exception:
                pass

        if target_hwnd:
            return self._paste_via_winapi(target_hwnd)
        return False

    def paste_requires_window_target(self) -> bool:
        return True

    def get_foreground_window_handle(self) -> int:
        try:
            import ctypes

            return int(ctypes.windll.user32.GetForegroundWindow())
        except Exception:
            return 0

    def get_top_level_window_handle(self, hwnd: int) -> int:
        if not hwnd:
            return 0
        try:
            import ctypes

            ga_root = 2
            top = int(ctypes.windll.user32.GetAncestor(int(hwnd), ga_root))
            return top or int(hwnd)
        except Exception:
            return int(hwnd)

    def has_foreground_text_caret(self) -> bool:
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", wintypes.LONG),
                    ("top", wintypes.LONG),
                    ("right", wintypes.LONG),
                    ("bottom", wintypes.LONG),
                ]

            class GUITHREADINFO(ctypes.Structure):
                _fields_ = [
                    ("cbSize", wintypes.DWORD),
                    ("flags", wintypes.DWORD),
                    ("hwndActive", wintypes.HWND),
                    ("hwndFocus", wintypes.HWND),
                    ("hwndCapture", wintypes.HWND),
                    ("hwndMenuOwner", wintypes.HWND),
                    ("hwndMoveSize", wintypes.HWND),
                    ("hwndCaret", wintypes.HWND),
                    ("rcCaret", RECT),
                ]

            user32 = ctypes.windll.user32
            fg = user32.GetForegroundWindow()
            if not fg:
                return False
            tid = user32.GetWindowThreadProcessId(fg, None)
            if not tid:
                return False
            info = GUITHREADINFO()
            info.cbSize = ctypes.sizeof(GUITHREADINFO)
            ok = user32.GetGUIThreadInfo(tid, ctypes.byref(info))
            if not ok:
                return False
            return bool(info.hwndCaret)
        except Exception:
            return False

    def is_valid_window_handle(self, hwnd: int) -> bool:
        if not hwnd:
            return False
        try:
            import ctypes

            return bool(ctypes.windll.user32.IsWindow(int(hwnd)))
        except Exception:
            return True

    @contextmanager
    def native_resolution(self) -> Iterator[float]:
        # The app itself is not DPI aware, so Windows would stretch and blur this window.
        previous = None
        user32 = None
        scale = 1.0
        try:
            import ctypes

            user32 = ctypes.WinDLL("user32")
            user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
            user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
            per_monitor_aware_v2 = -4
            previous = user32.SetThreadDpiAwarenessContext(per_monitor_aware_v2)
            if previous:
                scale = max(1.0, user32.GetDpiForSystem() / 96.0)
        except Exception:
            # Windows older than 10 1703 keeps the stretched window.
            previous = None
        try:
            yield scale
        finally:
            if previous:
                user32.SetThreadDpiAwarenessContext(previous)

    def set_layered_window_image(self, hwnd: int, image: Any) -> bool:
        try:
            import ctypes
            from ctypes import wintypes

            from PIL import Image

            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [
                    ("biSize", wintypes.DWORD),
                    ("biWidth", wintypes.LONG),
                    ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD),
                    ("biBitCount", wintypes.WORD),
                    ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD),
                    ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG),
                    ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD),
                ]

            class BLENDFUNCTION(ctypes.Structure):
                _fields_ = [
                    ("BlendOp", ctypes.c_ubyte),
                    ("BlendFlags", ctypes.c_ubyte),
                    ("SourceConstantAlpha", ctypes.c_ubyte),
                    ("AlphaFormat", ctypes.c_ubyte),
                ]

            # Private library handles keep these signatures away from other ctypes users.
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
            user32.GetAncestor.restype = wintypes.HWND
            user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
            user32.GetDC.restype = wintypes.HDC
            user32.GetDC.argtypes = [wintypes.HWND]
            user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
            user32.UpdateLayeredWindow.argtypes = [
                wintypes.HWND, wintypes.HDC, ctypes.c_void_p, ctypes.c_void_p, wintypes.HDC,
                ctypes.c_void_p, wintypes.COLORREF, ctypes.c_void_p, wintypes.DWORD,
            ]
            gdi32.CreateCompatibleDC.restype = wintypes.HDC
            gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
            gdi32.CreateDIBSection.restype = wintypes.HBITMAP
            gdi32.CreateDIBSection.argtypes = [
                wintypes.HDC, ctypes.c_void_p, wintypes.UINT,
                ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
            ]
            gdi32.SelectObject.restype = wintypes.HGDIOBJ
            gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
            gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
            gdi32.DeleteDC.argtypes = [wintypes.HDC]

            ga_root = 2
            gwl_exstyle = -20
            # Layered, and never activated, so clicking keeps the target app focused.
            wanted_style = 0x00080000 | 0x08000000
            top = user32.GetAncestor(int(hwnd), ga_root) or int(hwnd)
            style = user32.GetWindowLongW(top, gwl_exstyle)
            if style & wanted_style != wanted_style:
                user32.SetWindowLongW(top, gwl_exstyle, style | wanted_style)

            width, height = image.size
            red, green, blue, alpha = image.convert("RGBa").split()
            pixels = Image.merge("RGBA", (blue, green, red, alpha)).tobytes()
            header = BITMAPINFOHEADER(
                biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=width, biHeight=-height, biPlanes=1, biBitCount=32
            )
            screen_dc = user32.GetDC(None)
            memory_dc = gdi32.CreateCompatibleDC(screen_dc)
            bits = ctypes.c_void_p()
            bitmap = gdi32.CreateDIBSection(memory_dc, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
            try:
                if not bitmap or not bits:
                    return False
                ctypes.memmove(bits, pixels, len(pixels))
                previous = gdi32.SelectObject(memory_dc, bitmap)
                size = wintypes.SIZE(width, height)
                origin = wintypes.POINT(0, 0)
                blend = BLENDFUNCTION(0, 0, 255, 1)
                ok = user32.UpdateLayeredWindow(
                    top, screen_dc, None, ctypes.byref(size), memory_dc, ctypes.byref(origin), 0,
                    ctypes.byref(blend), 2,
                )
                gdi32.SelectObject(memory_dc, previous)
                return bool(ok)
            finally:
                if bitmap:
                    gdi32.DeleteObject(bitmap)
                gdi32.DeleteDC(memory_dc)
                user32.ReleaseDC(None, screen_dc)
        except Exception:
            return False

    def tray_available(self) -> bool:
        return pystray is not None

    def create_tray(
        self,
        name: str,
        title: str,
        image: Any,
        on_primary: Callable[[], None],
        on_settings: Callable[[], None],
        on_show_button: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> TrayHandle | None:
        if pystray is None or image is None:
            return None

        def _on_primary(icon, item):
            del icon, item
            on_primary()

        def _on_settings(icon, item):
            del icon, item
            on_settings()

        def _on_show_button(icon, item):
            del icon, item
            on_show_button()

        def _on_exit(icon, item):
            del icon, item
            on_exit()

        menu = pystray.Menu(
            pystray.MenuItem("Show Window", _on_primary),
            pystray.MenuItem("Settings", _on_settings),
            pystray.MenuItem("Show Button", _on_show_button),
            pystray.MenuItem("Exit", _on_exit),
            pystray.MenuItem("_OpenHidden", _on_primary, default=True, visible=False),
        )
        icon = pystray.Icon(name, image, title, menu)

        def run_icon() -> None:
            try:
                icon.run()
            except Exception:
                pass

        thread = threading.Thread(target=run_icon, daemon=True)
        thread.start()
        return TrayHandle(icon=icon, thread=thread)

    def stop_tray(self, tray: TrayHandle | None) -> None:
        if tray is None:
            return
        try:
            if tray.icon is not None:
                tray.icon.stop()
        except Exception:
            pass
        try:
            if tray.thread is not None and hasattr(tray.thread, "join"):
                tray.thread.join(timeout=0.5)
        except Exception:
            pass

    def check_permissions(self) -> dict[str, tuple[bool, str]]:
        return {
            "microphone": (True, "N/A on Windows"),
            "accessibility": (True, "N/A on Windows"),
            "input_monitoring": (True, "N/A on Windows"),
        }

    def open_system_settings(self, target: str) -> bool:
        target_key = (target or "").strip().lower()
        page = {"microphone": "privacy-microphone", "sound": "sound"}.get(target_key)
        if page:
            try:
                os.startfile(f"ms-settings:{page}")
                return True
            except Exception:
                return False
        return False

    def open_mic_settings(self) -> bool:
        return self.open_system_settings("microphone")

    @staticmethod
    def _paste_via_winapi(hwnd: int) -> bool:
        try:
            import ctypes

            user32 = ctypes.windll.user32
            wm_paste = 0x0302
            smto_abortifhung = 0x0002

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]

            class GUITHREADINFO(ctypes.Structure):
                _fields_ = [
                    ("cbSize", ctypes.c_ulong),
                    ("flags", ctypes.c_ulong),
                    ("hwndActive", ctypes.c_void_p),
                    ("hwndFocus", ctypes.c_void_p),
                    ("hwndCapture", ctypes.c_void_p),
                    ("hwndMenuOwner", ctypes.c_void_p),
                    ("hwndMoveSize", ctypes.c_void_p),
                    ("hwndCaret", ctypes.c_void_p),
                    ("rcCaret", RECT),
                ]

            target_hwnd = int(hwnd)
            user32.SetForegroundWindow(target_hwnd)
            time.sleep(0.05)

            thread_id = user32.GetWindowThreadProcessId(target_hwnd, None)
            if thread_id:
                info = GUITHREADINFO()
                info.cbSize = ctypes.sizeof(GUITHREADINFO)
                if user32.GetGUIThreadInfo(thread_id, ctypes.byref(info)):
                    focus_hwnd = int(info.hwndFocus or 0)
                    if focus_hwnd:
                        target_hwnd = focus_hwnd

            result = ctypes.c_ulong()
            ok = user32.SendMessageTimeoutW(
                target_hwnd,
                wm_paste,
                0,
                0,
                smto_abortifhung,
                300,
                ctypes.byref(result),
            )
            return bool(ok)
        except Exception:
            return False
