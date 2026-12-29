import json
import tempfile
import unittest
from pathlib import Path

import app as app_mod


class KnownTermTests(unittest.TestCase):
    def test_common_misspellings_become_the_real_name(self) -> None:
        for heard, wanted in (
            ("例如說C dance或者是github", "例如說Seedance或者是GitHub"),
            ("deep sick, loud code", "DeepSeek, Claude Code"),
            ("推上 git hub 再用 Cloud Flare", "推上 GitHub 再用 Cloudflare"),
        ):
            self.assertEqual(app_mod.fix_known_terms(heard), wanted)

    def test_addresses_ids_and_ordinary_words_stay(self) -> None:
        for text in ("https://github.com/a/b", "deepseek/deepseek-v4.1-flash", "claude-code", "dance class", "github.io", "neon light"):
            self.assertEqual(app_mod.fix_known_terms(text), text)

    def test_whisper_hint_keeps_user_terms_and_fits(self) -> None:
        hint = app_mod.build_whisper_hint(["MyBrand"], lambda value: len(value) // 3)
        self.assertTrue(hint.startswith("MyBrand, GitHub, Cloudflare"))
        self.assertLessEqual(len(hint) // 3, app_mod.WHISPER_HINT_TOKENS)


class PromptUpgradeTests(unittest.TestCase):
    def load(self, saved: dict, old_hashes=None) -> tuple[dict, bool]:
        original = app_mod.SYSTEM_PROMPT_JSON_PATH, app_mod.OLD_DEFAULT_PROMPT_HASHES
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "system_prompt.json"
            path.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
            app_mod.SYSTEM_PROMPT_JSON_PATH = path
            if old_hashes is not None:
                app_mod.OLD_DEFAULT_PROMPT_HASHES = old_hashes
            try:
                loaded = json.loads(app_mod._load_or_init_system_prompt_json())
                return loaded, path.with_name("system_prompt.previous.json").exists()
            finally:
                app_mod.SYSTEM_PROMPT_JSON_PATH, app_mod.OLD_DEFAULT_PROMPT_HASHES = original

    def test_edited_prompt_is_kept(self) -> None:
        self.assertEqual(self.load({"role": "mine"}), ({"role": "mine"}, False))

    def test_old_default_is_replaced_and_backed_up(self) -> None:
        canonical = json.dumps({"role": "old"}, ensure_ascii=False, sort_keys=True)
        digest = app_mod.hashlib.sha1(canonical.encode("utf-8")).hexdigest()[:16]
        self.assertEqual(self.load({"role": "old"}, {digest}), (app_mod.DEFAULT_SYSTEM_PROMPT_JSON, True))


if __name__ == "__main__":
    unittest.main()
