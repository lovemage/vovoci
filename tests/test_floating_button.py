import unittest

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
