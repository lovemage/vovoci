import unittest
from contextlib import contextmanager

import app as app_mod
from app import FLOATING_BUTTON_SIZE, FLOATING_PARROT_PATH, RefineApp


@unittest.skipIf(app_mod.Image is None, "Pillow is not installed")
class FloatingButtonImageTests(unittest.TestCase):
    def test_parrot_animation_is_round_and_moves(self) -> None:
        frames = app_mod.load_floating_button_frames(FLOATING_PARROT_PATH, FLOATING_BUTTON_SIZE)

        self.assertGreater(len(frames), 1)
        for frame, duration in frames:
            self.assertEqual(frame.size, (FLOATING_BUTTON_SIZE, FLOATING_BUTTON_SIZE))
            self.assertGreaterEqual(duration, 20)
            last = FLOATING_BUTTON_SIZE - 1
            for corner in ((0, 0), (last, 0), (0, last), (last, last)):
                self.assertEqual(frame.getpixel(corner)[3], 0)
            self.assertEqual(frame.getpixel((FLOATING_BUTTON_SIZE // 2,) * 2)[3], 255)
        self.assertGreater(len({frame.tobytes() for frame, _duration in frames}), 1)

    def test_recording_ring_keeps_corners_transparent(self) -> None:
        frame, _duration = app_mod.load_floating_button_frames(FLOATING_PARROT_PATH, FLOATING_BUTTON_SIZE)[0]
        ringed = app_mod.add_floating_button_ring(frame, (255, 0, 0, 255))

        self.assertEqual(ringed.getpixel((0, 0))[3], 0)
        self.assertGreater(ringed.getpixel((3, FLOATING_BUTTON_SIZE // 2))[0], 200)


    def test_busy_ring_is_green_and_turns(self) -> None:
        rings = app_mod.build_busy_rings(FLOATING_BUTTON_SIZE)

        self.assertGreater(len({ring.tobytes() for ring in rings}), 1)
        for ring in rings:
            self.assertEqual(ring.getpixel((0, 0))[3], 0)
            self.assertEqual(ring.getpixel((FLOATING_BUTTON_SIZE // 2,) * 2)[3], 0)
            red, green, blue, alpha = ring.getpixel((2, FLOATING_BUTTON_SIZE // 2))
            self.assertGreater(alpha, 200)
            self.assertGreater(green, max(red, blue))


class FloatingButtonClickTests(unittest.TestCase):
    def make_app(self, recording=False):
        app = RefineApp.__new__(RefineApp)
        app.actions = []
        app.timers = {}

        class Root:
            def after(self, _ms, callback):
                app.timers["click"] = callback
                return "click"

            def after_cancel(self, timer):
                app.timers.pop(timer)

        app.root = Root()
        app._is_recording = recording
        app._floating_button_dragged = False
        app._floating_button_click_after_id = None
        app._floating_button_last_click = 0.0
        app._toggle_floating_button_recording = lambda: app.actions.append("toggle")
        app._cancel_active_audio_pipeline = lambda *_args: app.actions.append("cancel")
        app._restore_from_tray = lambda: app.actions.append("open")
        return app

    def click(self, app):
        app._floating_button_drag_start = (0, 0, 0, 0)
        app._activate_floating_button()

    def test_single_click_records_after_the_double_click_time(self) -> None:
        app = self.make_app()
        self.click(app)
        self.assertEqual(app.actions, [])
        app.timers["click"]()
        self.assertEqual(app.actions, ["toggle"])

    def test_double_click_opens_the_window_without_recording(self) -> None:
        app = self.make_app()
        self.click(app)
        self.click(app)
        self.assertEqual(app.actions, ["open"])
        self.assertEqual(app.timers, {})

    def test_slow_double_click_drops_the_recording_it_started(self) -> None:
        app = self.make_app()
        self.click(app)
        app._is_recording = True
        self.click(app)
        self.assertEqual(app.actions, ["cancel", "open"])

    def test_small_hand_movement_is_still_a_click(self) -> None:
        app = self.make_app()

        class Platform:
            @contextmanager
            def native_resolution(self):
                yield 2.0

        class Window:
            moves = []
            geometry = moves.append

            def update_idletasks(self):
                pass

        app.platform = Platform()
        app._floating_button_window = Window()
        app._floating_button_drag_start = (100, 100, 0, 0)
        app._floating_button_pointer = lambda _window: (112, 104)
        app._drag_floating_button()
        self.assertFalse(app._floating_button_dragged)
        app._floating_button_pointer = lambda _window: (130, 100)
        app._drag_floating_button()
        self.assertTrue(app._floating_button_dragged)
        self.assertEqual(Window.moves, ["+30+0"])

    def test_state_covers_transcribing_and_refining(self) -> None:
        app = self.make_app()
        for recording, transcribing, refining, wanted in (
            (False, False, False, "idle"),
            (True, False, False, "recording"),
            (False, True, False, "busy"),
            (False, False, True, "busy"),
        ):
            app._is_recording, app._is_transcribing, app._is_refining = recording, transcribing, refining
            self.assertEqual(app._floating_button_state(), wanted)


@unittest.skipIf(app_mod.np is None, "NumPy is not installed")
class SilentMicrophoneTests(unittest.TestCase):
    def test_only_a_dead_microphone_counts_as_silent(self) -> None:
        np = app_mod.np
        dead = np.zeros(32000, dtype="float32")
        dead[:400] = 0.013  # click when the device opens
        self.assertTrue(app_mod.is_silent_audio(dead))
        quiet_speech = np.sin(np.arange(32000) / 20).astype("float32") * 0.004
        self.assertFalse(app_mod.is_silent_audio(quiet_speech))


class ModelSearchTests(unittest.TestCase):
    MODELS = ["deepseek/deepseek-v4.1-flash", "google/gemini-3.8-flash", "openai/gpt-5-mini"]

    def test_search_ignores_case_spaces_and_word_order(self) -> None:
        for search in ("Deepseek", "deep seek", "flash deepseek", " DeepSeek v4.1 "):
            self.assertEqual(app_mod.filter_models(self.MODELS, search), self.MODELS[:1], search)
        self.assertEqual(app_mod.filter_models(self.MODELS, ""), self.MODELS)
        self.assertEqual(app_mod.filter_models(self.MODELS, "nothing"), [])


class MinimizeToTrayTests(unittest.TestCase):
    def test_closing_the_window_shows_the_floating_button(self) -> None:
        app = RefineApp.__new__(RefineApp)
        shown = []
        app.platform = type("Platform", (), {"tray_available": lambda self: True})()
        app.root = type("Root", (), {"withdraw": lambda self: None})()
        app.status_var = type("Var", (), {"set": lambda self, value: None})()
        app._t = lambda key: key
        app._tray_handle = object()
        app._start_tray_icon = lambda: None
        app._show_floating_button = lambda: shown.append(True)

        app._minimize_to_tray()

        self.assertEqual(shown, [True])


if __name__ == "__main__":
    unittest.main()
