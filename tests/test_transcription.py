import threading
import unittest
from types import SimpleNamespace

import numpy as np

from app import RefineApp, is_sparse_transcript, whisper_token_limit


class TranscriptionTests(unittest.TestCase):
    def run_worker(self, results: list) -> tuple[str, list]:
        calls, done = [], []

        class Model:
            def transcribe(self, _source, **options):
                calls.append(options)
                text, speech_s = results.pop(0)
                return [SimpleNamespace(text=text)], SimpleNamespace(duration_after_vad=speech_s)

        app = RefineApp.__new__(RefineApp)
        app._pipeline_token = 1
        app._is_model_cached = lambda _name: True
        app._get_whisper_model = lambda _name: Model()
        app._set_transcript_to_input = lambda _token, text, _refine: done.append(text)
        app.root = SimpleNamespace(after=lambda _delay, func, *args: func(*args))
        app._transcribe_worker(1, np.ones(16000 * 20, np.float32), 16000, "medium", "zh", True)
        return done[0], calls

    def test_no_prompt_is_sent_because_it_makes_whisper_drop_speech(self) -> None:
        text, calls = self.run_worker([("這是一段正常長度的說話內容沒有漏字", 10.0)])
        self.assertEqual(text, "這是一段正常長度的說話內容沒有漏字")
        self.assertEqual(len(calls), 1)
        self.assertFalse(calls[0].get("initial_prompt") or calls[0].get("hotwords"))
        self.assertFalse(calls[0]["without_timestamps"])

    def test_long_speech_with_few_words_is_recognised_again(self) -> None:
        text, calls = self.run_worker([("女主動漫", 18.0), ("女主角的動漫風格要再調整一下", 18.0)])
        self.assertEqual(text, "女主角的動漫風格要再調整一下")
        self.assertTrue(calls[1]["vad_filter"])
        self.assertLess(calls[1]["vad_parameters"]["threshold"], 0.5)

    def test_sparse_and_limit(self) -> None:
        self.assertTrue(is_sparse_transcript("Codex 電影", 45.0))
        self.assertFalse(is_sparse_transcript("好", 1.0))
        self.assertFalse(is_sparse_transcript("push it to the main branch now", 5.0))
        self.assertLessEqual(whisper_token_limit(600), 440)


if __name__ == "__main__":
    unittest.main()
