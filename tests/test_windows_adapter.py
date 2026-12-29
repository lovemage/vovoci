import queue
import time
import unittest

import platforms.windows as windows_mod
from platforms.windows import WindowsPlatformAdapter


class _DummyMenuItem:
    def __init__(self, text, callback, default=False, visible=True):
        self.text = text
        self.callback = callback
        self.default = default
        self.visible = visible


class _DummyMenu:
    def __init__(self, *items):
        self.items = list(items)


class _DummyIcon:
    def __init__(self, name, image, title, menu):
        self.name = name
        self.image = image
        self.title = title
        self.menu = menu
        self.stopped = False

    def run(self):
        return None

    def stop(self):
        self.stopped = True


class _DummyThread:
    def __init__(self, target=None, daemon=None):
        self.target = target
        self.daemon = daemon
        self.started = False
        self.join_called = False

    def start(self):
        self.started = True

    def join(self, timeout=None):
        del timeout
        self.join_called = True


class _DummyPystray:
    MenuItem = _DummyMenuItem
    Menu = _DummyMenu
    Icon = _DummyIcon


class WindowsAdapterTests(unittest.TestCase):
    def test_create_tray_has_show_window_item(self) -> None:
        adapter = WindowsPlatformAdapter()
        orig_pystray = windows_mod.pystray
        orig_thread = windows_mod.threading.Thread
        try:
            windows_mod.pystray = _DummyPystray
            windows_mod.threading.Thread = _DummyThread
            tray = adapter.create_tray(
                name="VOVOCI",
                title="VOVOCI",
                image=object(),
                on_primary=lambda: None,
                on_settings=lambda: None,
                on_show_button=lambda: None,
                on_exit=lambda: None,
            )
            self.assertIsNotNone(tray)
            labels = [item.text for item in tray.icon.menu.items]
            self.assertIn("Show Window", labels)
            self.assertIn("Show Button", labels)
            adapter.stop_tray(tray)
            self.assertTrue(tray.icon.stopped)
            self.assertTrue(tray.thread.join_called)
        finally:
            windows_mod.pystray = orig_pystray
            windows_mod.threading.Thread = orig_thread

    def test_hotkey_reports_each_press_and_release_of_its_own_key(self) -> None:
        held = set()
        calls = queue.Queue()
        orig = windows_mod._is_key_down
        windows_mod._is_key_down = lambda virtual_key: virtual_key in held
        adapter = WindowsPlatformAdapter()
        try:
            binding = adapter.register_hotkeys(
                "right alt", lambda _e: calls.put("press"), lambda _e: calls.put("release")
            )
            self.assertTrue(adapter.hotkey_binding_alive(binding))
            time.sleep(0.05)
            for _ in range(2):
                held.add(windows_mod._VIRTUAL_KEYS["right alt"])
                self.assertEqual(calls.get(timeout=2), "press")
                held.clear()
                self.assertEqual(calls.get(timeout=2), "release")
            held.add(windows_mod._VIRTUAL_KEYS["left alt"])
            time.sleep(0.05)
            self.assertTrue(calls.empty())
            adapter.unregister_hotkeys(binding)
            self.assertFalse(adapter.hotkey_binding_alive(binding))
            binding.thread.join(2)
        finally:
            windows_mod._is_key_down = orig

    def test_every_hotkey_option_has_a_virtual_key(self) -> None:
        from app import HOTKEY_OPTIONS, TRANSLATE_HOTKEY_OPTIONS

        for name in {*HOTKEY_OPTIONS.values(), *TRANSLATE_HOTKEY_OPTIONS.values()}:
            self.assertIn(name, windows_mod._VIRTUAL_KEYS)


if __name__ == "__main__":
    unittest.main()
