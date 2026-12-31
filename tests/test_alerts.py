import threading
import unittest
from unittest import mock

import app as app_mod
from app import RefineApp


class AlertTests(unittest.TestCase):
    def make_app(self, hidden=False):
        app = RefineApp.__new__(RefineApp)
        app._alerts, app._dismissed_alerts, app._announced_alerts = {}, {}, {}
        app._alert_frame = None
        app._window_hidden_to_tray = hidden
        app._is_recording = app._is_transcribing = app._is_refining = False
        app._audio_lock = threading.Lock()
        app.notices = []
        app._notify = lambda message, seconds=4, on_click=None: app.notices.append(message)
        app._t = lambda key: key
        return app

    def test_hidden_window_announces_each_problem_once(self) -> None:
        app = self.make_app(hidden=True)
        app._set_alert("model", "missing")
        app._set_alert("model", "missing")
        self.assertEqual(app.notices, ["missing"])
        app._set_alert("model", "")
        self.assertEqual(app._alerts, {})
        app._set_alert("model", "missing")
        self.assertEqual(app.notices, ["missing", "missing"])

    def test_update_waits_for_dictation_but_not_forever(self) -> None:
        app = self.make_app()
        app._update_info = None
        app.app_version = "1.0.0"
        app._save_config = mock.Mock()
        app._on_close = mock.Mock()
        app.root = mock.Mock()
        app._is_refining = True
        with mock.patch.object(app_mod.updater, "restart_into") as restart, mock.patch.object(app_mod.time, "monotonic") as clock:
            clock.return_value = 100.0
            app._finish_update("staged", "portable")
            restart.assert_not_called()
            self.assertEqual(app._alerts["update"][0], "update_waiting")
            _delay, func, *args = app.root.after.call_args.args
            clock.return_value += app_mod.UPDATE_BUSY_WAIT_SEC - 1
            func(*args)
            restart.assert_not_called()
            clock.return_value += 2
            app._is_refining, app._is_recording = False, True
            func(*args)
            restart.assert_not_called()  # Never cut off someone who is speaking.
            app._is_recording, app._is_refining = False, True
            func(*args)
            restart.assert_called_once()
            app._on_close.assert_called_once()

    def test_every_language_has_every_text(self) -> None:
        english = set(app_mod.UI_STRINGS["English"])
        for language, texts in app_mod.UI_STRINGS.items():
            self.assertEqual(set(texts), english, language)

    def test_dismissed_alert_returns_when_the_problem_changes(self) -> None:
        app = self.make_app()
        app._set_alert("update", "v1")
        app._dismiss_alert("update")
        self.assertEqual(app._dismissed_alerts, {"update": "v1"})
        app._set_alert("update", "v2")
        self.assertNotEqual(app._dismissed_alerts["update"], app._alerts["update"][0])

    @unittest.skipIf(app_mod.np is None, "NumPy is not installed")
    def test_microphone_states(self) -> None:
        np = app_mod.np
        app = self.make_app()
        room = np.random.default_rng(1).normal(0, 0.001, (9600, 1)).astype("float32")
        fake = mock.Mock()
        fake.query_devices.return_value = {"name": "Mic", "default_samplerate": 16000}
        with mock.patch.object(app_mod, "sd", fake):
            fake.rec.return_value = room
            self.assertEqual(app._probe_microphone()[0], "ok")
            fake.rec.return_value = room * 0
            self.assertEqual(app._probe_microphone(), ("silent", "Mic"))
            fake.rec.side_effect = RuntimeError("in use")
            self.assertEqual(app._probe_microphone(), ("blocked", "in use"))
            fake.query_devices.side_effect = ValueError("no default input device")
            self.assertEqual(app._probe_microphone()[0], "missing")


if __name__ == "__main__":
    unittest.main()
