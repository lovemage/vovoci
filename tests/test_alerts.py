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
