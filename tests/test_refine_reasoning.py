import io
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock
from urllib import error

import app as app_mod
from app import RefineApp, build_reasoning_attempts, is_implausible_refinement, is_reasoning_option_rejected


class _FakeResponse:
    def __init__(self, data: dict) -> None:
        self._body = io.BytesIO(json.dumps(data).encode("utf-8"))

    def read1(self, size: int) -> bytes:
        return self._body.read(size)

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *exc) -> None:
        return None


class _FakeRoot:
    def __init__(self) -> None:
        self.calls = []

    def after(self, _delay, func, *args) -> None:
        self.calls.append((func, args))


def _ok_response(text: str = "refined") -> _FakeResponse:
    return _FakeResponse({"choices": [{"message": {"content": text}}]})


def _http_error(code: int, body: str) -> error.HTTPError:
    return error.HTTPError("https://example.test", code, "error", {}, io.BytesIO(body.encode("utf-8")))


class RefineReasoningTests(unittest.TestCase):
    def _make_app(self) -> RefineApp:
        app = RefineApp.__new__(RefineApp)
        app.root = _FakeRoot()
        app._set_output = lambda token, text, status: ("output", text)
        app._set_error = lambda token, message: ("error", message)
        app._use_original_text = lambda token, text: ("original", text)
        app._reasoning_choice = {}
        app._fixed_temperature_models = set()
        return app

    def _run_worker(self, app: RefineApp, provider: str, responses: list, level: str = "off", text: str = "hello", check: bool = True) -> list:
        sent = []

        def fake_urlopen(req, timeout=0):
            sent.append(json.loads(req.data.decode("utf-8")))
            result = responses.pop(0)
            if isinstance(result, Exception):
                raise result
            return result

        with mock.patch("app.request.urlopen", side_effect=fake_urlopen):
            app._refine_worker(None, provider, "https://example.test/v1", "sk-test", "some/model", "sys", text, level, check)
        return sent

    def test_no_reasoning_options_per_provider(self) -> None:
        self.assertEqual(build_reasoning_attempts("OpenRouter", "off")[0], {"reasoning": {"enabled": False}})
        self.assertEqual(build_reasoning_attempts("Google Gemini API", "off")[0], {"reasoning_effort": "none"})
        self.assertEqual(build_reasoning_attempts("Local Model", "off"), [{}])
        self.assertEqual(build_reasoning_attempts("NVIDIA NIM", "off"), [{}])

    def test_chosen_level_is_sent_and_falls_back_to_the_provider_default(self) -> None:
        for level in ("low", "medium", "high"):
            self.assertEqual(build_reasoning_attempts("OpenRouter", level), [{"reasoning": {"effort": level}}, {}])
            self.assertEqual(build_reasoning_attempts("Local Model", level), [{"reasoning_effort": level}, {}])

    def test_rejected_level_is_remembered(self) -> None:
        app = self._make_app()
        rejection = _http_error(400, "model does not support thinking")
        self.assertEqual(len(self._run_worker(app, "Local Model", [rejection, _ok_response()], "low")), 2)
        sent = self._run_worker(app, "Local Model", [_ok_response()], "low")
        self.assertNotIn("reasoning_effort", sent[0])

    def test_temperature_is_dropped_when_the_model_rejects_it(self) -> None:
        app = self._make_app()
        rejection = _http_error(400, "Unsupported value: 'temperature' does not support 0.1 with this model.")
        sent = self._run_worker(app, "OpenAI Compatible", [rejection, _ok_response()], "low")
        self.assertNotIn("temperature", sent[1])
        self.assertEqual(sent[1]["reasoning_effort"], "low")
        self.assertEqual(app.root.calls[-1][1][1], "refined")

    def test_text_cut_to_a_few_words_is_retried_then_original_is_kept(self) -> None:
        speech = "登入頁面的按鈕太小了手機上很難按你幫我放大然後價格也要改"
        app = self._make_app()
        self._run_worker(app, "OpenRouter", [_ok_response("好的"), _ok_response(speech)], text=speech)
        self.assertIs(app.root.calls[-1][0], app._set_output)
        self._run_worker(app, "OpenRouter", [_ok_response("好的"), _ok_response("")], text=speech)
        func, args = app.root.calls[-1]
        self.assertIs(func, app._use_original_text)
        self.assertEqual(args[1], speech)
        # A translation can be much shorter or longer, so its length is not checked.
        self.assertEqual(len(self._run_worker(app, "OpenRouter", [_ok_response("OK")], text=speech, check=False)), 1)

    def test_connection_kept_open_without_an_answer_is_given_up(self) -> None:
        """OpenRouter sends blank data while a model is busy, so a socket timeout alone never ends the wait."""
        stop = threading.Event()

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                self.send_response(200)
                self.end_headers()
                try:
                    while not stop.wait(0.05):
                        self.wfile.write(b" \n")
                        self.wfile.flush()
                except OSError:
                    pass

            def log_message(self, *_args) -> None:
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        app = self._make_app()
        try:
            started = time.monotonic()
            with mock.patch.dict(app_mod.REFINE_TIME_LIMITS, {"low": 0.5}):
                base = f"http://127.0.0.1:{server.server_port}"
                app._refine_worker(None, "OpenRouter", base, "sk-test", "some/model", "sys", "hello", "low")
            self.assertLess(time.monotonic() - started, 5)
        finally:
            stop.set()
            server.shutdown()
            server.server_close()
        func, args = app.root.calls[-1]
        self.assertIs(func, app._set_error)
        self.assertEqual(args[1], "refine_timeout")

    def test_implausible_refinement(self) -> None:
        self.assertFalse(is_implausible_refinement("嗯那個好", "好。"))
        self.assertTrue(is_implausible_refinement("這個要怎麼做", "首先" * 40))
        self.assertTrue(is_implausible_refinement("hello", "hel", "length"))

    def test_reasoning_rejection_detection(self) -> None:
        self.assertTrue(is_reasoning_option_rejected(400, '{"error":"Reasoning is mandatory for this endpoint"}'))
        self.assertTrue(is_reasoning_option_rejected(400, "thinking cannot be disabled"))
        self.assertFalse(is_reasoning_option_rejected(400, "invalid model"))
        self.assertFalse(is_reasoning_option_rejected(401, "reasoning"))

    def test_openrouter_request_disables_reasoning(self) -> None:
        app = self._make_app()
        sent = self._run_worker(app, "OpenRouter", [_ok_response()])

        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["reasoning"], {"enabled": False})
        self.assertEqual(sent[0]["messages"][1]["content"], "hello")
        func, args = app.root.calls[-1]
        self.assertIs(func, app._set_output)
        self.assertEqual(args[1], "refined")

    def test_local_model_request_has_no_reasoning_fields(self) -> None:
        app = self._make_app()
        sent = self._run_worker(app, "Local Model", [_ok_response()])

        self.assertNotIn("reasoning", sent[0])
        self.assertNotIn("reasoning_effort", sent[0])

    def test_retries_with_minimal_reasoning_when_it_cannot_be_disabled(self) -> None:
        app = self._make_app()
        rejection = _http_error(400, '{"error":{"message":"Reasoning is mandatory for this endpoint"}}')
        sent = self._run_worker(app, "OpenRouter", [rejection, _ok_response("fallback")])

        self.assertEqual(len(sent), 2)
        self.assertEqual(sent[1]["reasoning"], {"effort": "minimal"})
        func, args = app.root.calls[-1]
        self.assertIs(func, app._set_output)
        self.assertEqual(args[1], "fallback")

    def test_retries_with_defaults_when_minimal_reasoning_is_rejected_too(self) -> None:
        app = self._make_app()
        rejections = [_http_error(400, "reasoning effort is not supported") for _ in range(3)]
        sent = self._run_worker(app, "OpenRouter", [*rejections, _ok_response("fallback")])

        self.assertEqual(len(sent), 4)
        self.assertNotIn("reasoning", sent[3])
        self.assertEqual(app.root.calls[-1][1][1], "fallback")

    def test_unrelated_http_error_is_reported_with_detail(self) -> None:
        app = self._make_app()
        sent = self._run_worker(app, "OpenRouter", [_http_error(404, "model not found")])

        self.assertEqual(len(sent), 1)
        func, args = app.root.calls[-1]
        self.assertIs(func, app._set_error)
        self.assertEqual(args[1], "HTTP 404: model not found")


if __name__ == "__main__":
    unittest.main()
