import json
import unittest

from app import RefineApp, join_transcript_segments, resolve_translate_target


class _Var:
    def __init__(self, value) -> None:
        self.value = value

    def get(self):
        return self.value

    def set(self, value) -> None:
        self.value = value


class TranslateModeTests(unittest.TestCase):
    def test_follow_input_falls_back_to_a_real_target_language(self) -> None:
        self.assertEqual(resolve_translate_target("Follow Input"), "English")
        self.assertEqual(resolve_translate_target(""), "English")
        self.assertEqual(resolve_translate_target("Japanese"), "Japanese")

    def test_translation_prompt_has_no_do_not_translate_rules(self) -> None:
        app = RefineApp.__new__(RefineApp)
        app.custom_terms = [{"term": "vo vo ci", "preferred": "VOVOCI", "note": ""}]

        raw = app._build_translation_system_prompt("English")
        prompt = json.loads(raw)

        self.assertEqual(prompt["target_language"], "English")
        self.assertNotIn("NOT translation", raw)
        self.assertNotIn("preserve original language", raw)
        self.assertIn({"term": "vo vo ci", "preferred": "VOVOCI"}, prompt["vocabulary"])

    def test_changing_translate_settings_applies_immediately(self) -> None:
        app = RefineApp.__new__(RefineApp)
        saves = []
        app._save_config = lambda: saves.append(True)
        app.enable_local_stt_var = _Var(True)
        app.voice_lang_command_enabled_var = _Var(True)
        app.voice_lang_modifier_hotkey_var = _Var("Left Shift")
        app._translate_enabled = False
        app._translate_modifier_key = "right shift"

        app._on_translate_hotkey_change()

        self.assertTrue(app._translate_enabled)
        self.assertEqual(app._translate_modifier_key, "left shift")
        self.assertEqual(saves, [True])

    def test_segments_join_without_spaces_inside_chinese(self) -> None:
        self.assertEqual(join_transcript_segments([" 今天天氣", "很好。", "Hello", " world "]), "今天天氣很好。Hello world")
        self.assertEqual(join_transcript_segments([None, " "]), "")

    def test_setup_problem_keeps_dictated_text(self) -> None:
        app = RefineApp.__new__(RefineApp)
        errors = []
        app._refine_quick_output_mode = "paste"
        app.latest_transcript = "dictated text"
        app.status_var = _Var("")
        app._set_error = lambda token, message: errors.append((token, message))

        app._abort_refine(7, "Missing API Key", "Please enter your API key.")

        self.assertEqual(errors, [(7, "Please enter your API key.")])


if __name__ == "__main__":
    unittest.main()
