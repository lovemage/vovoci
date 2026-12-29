import hashlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import updater

URL = updater.RELEASE_URL_PREFIX + "v9.9.9/"


def asset(name: str, digest: str = "sha256:" + "0" * 64) -> dict:
    return {"name": name, "browser_download_url": URL + name, "digest": digest, "size": 0}


class UpdaterTests(unittest.TestCase):
    def test_picks_the_file_that_matches_the_installation(self) -> None:
        assets = [asset("VOVOCI-Linux-9.9.9-x86_64.tar.gz"), asset("VOVOCI-portable-9.9.9.zip"), asset("VOVOCI-Setup-9.9.9.exe")]
        self.assertEqual(updater.pick_asset(assets, "portable")["name"], "VOVOCI-portable-9.9.9.zip")
        self.assertEqual(updater.pick_asset(assets, "installer")["name"], "VOVOCI-Setup-9.9.9.exe")
        self.assertIsNone(updater.pick_asset(assets, "manual"))

    def test_refuses_files_without_checksum_or_from_elsewhere(self) -> None:
        other = asset("VOVOCI-portable-9.9.9.zip")
        other["browser_download_url"] = "https://example.com/VOVOCI-portable-9.9.9.zip"
        self.assertIsNone(updater.pick_asset([asset("VOVOCI-portable-9.9.9.zip", ""), other], "portable"))

    def test_download_with_wrong_checksum_is_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.bin"
            source.write_bytes(b"data")
            for digest, ok in ((hashlib.sha256(b"data").hexdigest(), True), ("0" * 64, False)):
                item = {"name": "a.zip", "browser_download_url": source.as_uri(), "digest": f"sha256:{digest}", "size": 4}
                if ok:
                    self.assertEqual(updater.download(item, Path(folder) / "u", lambda _p: None).read_bytes(), b"data")
                else:
                    with self.assertRaises(RuntimeError):
                        updater.download(item, Path(folder) / "u", lambda _p: None)
                    self.assertFalse((Path(folder) / "u" / "a.zip").exists())

    @unittest.skipUnless(sys.platform == "win32", "Windows updater")
    def test_portable_swap_replaces_files_and_restores_them_on_failure(self) -> None:
        script_text = updater._PORTABLE_SCRIPT.replace("Start-Process -FilePath (Join-Path $AppDir 'VOVOCI.exe') -WorkingDirectory $AppDir", "")
        script_text = script_text.replace("$try -le 20", "$try -le 2").replace("$try -eq 20", "$try -eq 2")
        for locked in (False, True):
            with self.subTest(locked=locked), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                app_dir, updates = root / "my app", root / "updates"
                (app_dir / "_internal").mkdir(parents=True)
                (app_dir / "_internal" / "lib.txt").write_text("old")
                (app_dir / updater.APP_EXE).write_text("old")
                (app_dir / "crash.log").write_text("keep")
                updates.mkdir()
                with zipfile.ZipFile(updates / "p.zip", "w") as archive:
                    archive.writestr(updater.APP_EXE, "new")
                    archive.writestr("_internal/lib.txt", "new")
                staged = updater.prepare(updates / "p.zip", "portable", app_dir)
                script = updates / "apply.ps1"
                script.write_text(script_text, encoding="utf-8-sig")
                command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
                           "-AppPid", "999999", "-AppDir", str(app_dir), "-Staged", str(staged)]
                handle = open(app_dir / updater.APP_EXE) if locked else None
                try:
                    subprocess.run(command, check=True, capture_output=True, timeout=60)
                finally:
                    if handle:
                        handle.close()
                wanted = "old" if locked else "new"
                self.assertEqual((app_dir / updater.APP_EXE).read_text(), wanted)
                self.assertEqual((app_dir / "_internal" / "lib.txt").read_text(), wanted)
                self.assertEqual((app_dir / "crash.log").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
