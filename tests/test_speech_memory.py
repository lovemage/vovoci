import os
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import app as app_mod
from app import RefineApp, whisper_cpu_threads


class Var:
    def __init__(self, value) -> None:
        self.value = value

    def get(self):
        return self.value

    def set(self, value) -> None:
        self.value = value


class SpeechMemoryTests(unittest.TestCase):
    def make_app(self):
        app = RefineApp.__new__(RefineApp)
        app._whisper_model = app._whisper_model_name = None
        app._whisper_last_used = 0.0
        app._whisper_model_lock = threading.Lock()
        app._stt_error = app._stt_loading = None
        app._is_recording = app._is_transcribing = app._is_preloading_stt = False
        app._is_model_cached = lambda _name: True
        return app

    def test_memory_limits_are_set_before_the_libraries_load(self) -> None:
        self.assertIn("CT2_USE_MKL", os.environ)
        self.assertIn("OPENBLAS_NUM_THREADS", os.environ)

    def test_threads_follow_the_processor(self) -> None:
        self.assertEqual([whisper_cpu_threads(n) for n in (None, 4, 8, 12, 16, 64)], [0, 0, 0, 6, 8, 8])

    def test_previous_model_is_freed_before_the_next_one_loads(self) -> None:
        app = self.make_app()
        held = []

        def load(name, **_options):
            held.append(app._whisper_model)
            return name

        with mock.patch.object(app_mod, "WhisperModel", load):
            self.assertEqual(app._get_whisper_model("small"), "small")
            self.assertEqual(app._get_whisper_model("medium"), "medium")
            self.assertEqual(app._get_whisper_model("medium"), "medium")
        self.assertEqual(held, [None, None])

    def test_float32_is_only_for_processors_without_int8(self) -> None:
        for error, expected in ((ValueError("int8"), ["int8", "float32"]), (RuntimeError("network"), ["int8"])):
            app, types = self.make_app(), []

            def load(_name, compute_type, **_options):
                types.append(compute_type)
                if compute_type == "int8":
                    raise error
                return "model"

            with mock.patch.object(app_mod, "WhisperModel", load):
                try:
                    app._get_whisper_model("medium")
                except RuntimeError:
                    pass
            self.assertEqual(types, expected)

    def test_idle_model_is_released_but_never_during_dictation(self) -> None:
        app = self.make_app()
        app._whisper_model, app._whisper_model_name, app._whisper_last_used = "model", "small", 100.0
        with mock.patch.object(app_mod.time, "monotonic") as clock:
            clock.return_value = 100.0 + app_mod.STT_IDLE_UNLOAD_SEC - 1
            app._release_idle_whisper_model()
            self.assertEqual(app._whisper_model, "model")
            clock.return_value += 2
            app._is_recording = True
            app._release_idle_whisper_model()
            self.assertEqual(app._whisper_model, "model")
            app._is_recording = False
            app._release_idle_whisper_model()
            self.assertIsNone(app._whisper_model)


class OutputModeTests(unittest.TestCase):
    def deliver(self, use_ai: bool) -> list:
        app, calls = RefineApp.__new__(RefineApp), []
        app._pipeline_token = 1
        app._translate_hotkey_active = False
        app.latest_transcript = ""
        app.append_input_var, app.auto_paste_var, app.status_var = Var(False), Var(True), Var("")
        app._t = lambda key: key
        app._hide_notice = app._hide_recording_overlay = lambda: None
        app._run_refine_from_hotkey = lambda: calls.append("ai")
        app._append_history = lambda text: calls.append(("history", text))
        app._save_config = lambda silent=False: None
        app._paste_text_to_active_window = lambda text: calls.append(("paste", text))
        with mock.patch.object(app_mod, "sys", SimpleNamespace(platform="win32")):
            app._set_transcript_to_input(1, "hello", use_ai)
        return calls

    def test_speech_only_pastes_the_words_without_ai(self) -> None:
        self.assertEqual(self.deliver(False), [("history", "hello"), ("paste", "hello")])

    def test_ai_mode_refines(self) -> None:
        self.assertEqual(self.deliver(True), ["ai"])

    def test_api_key_is_only_asked_for_when_ai_is_used(self) -> None:
        for refine, translate, warned in ((False, False, False), (True, False, True), (False, True, True)):
            app, alerts = RefineApp.__new__(RefineApp), {}
            app.provider_var, app.api_key_var = Var("OpenRouter"), Var("")
            app.auto_refine_after_stt_var, app.voice_lang_command_enabled_var = Var(refine), Var(translate)
            app._provider_requires_api_key = lambda _provider: True
            app._t = lambda key: key
            app._set_alert = lambda key, message, _action: alerts.update({key: message})
            app._check_api_key_alert()
            self.assertEqual(bool(alerts["api_key"]), warned)


if __name__ == "__main__":
    unittest.main()
