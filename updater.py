"""Download a VOVOCI release, verify it, and restart into it (Windows builds only)."""

import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Callable
from urllib import request

APP_EXE = "VOVOCI.exe"
RELEASE_URL_PREFIX = "https://github.com/lovemage/vovoci/releases/download/"

# Runs after VOVOCI has closed. Every replaced item is kept until the new ones are in place.
_PORTABLE_SCRIPT = r"""
param([int]$AppPid, [string]$AppDir, [string]$Staged)
$ErrorActionPreference = 'Stop'
try { Wait-Process -Id $AppPid -Timeout 20 -ErrorAction Stop } catch {}
# Close a copy that did not end by itself; its settings are already saved.
Get-Process -Id $AppPid -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq 'VOVOCI' } | Stop-Process -Force -ErrorAction SilentlyContinue
$backup = Join-Path (Split-Path $Staged) 'previous'
$moved = @()
if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Recurse -Force }
New-Item -ItemType Directory -Path $backup | Out-Null
try {
    foreach ($item in Get-ChildItem -LiteralPath $Staged -Force) {
        $target = Join-Path $AppDir $item.Name
        for ($try = 1; $try -le 20; $try++) {
            try {
                if (Test-Path -LiteralPath $target) { Move-Item -LiteralPath $target -Destination $backup }
                break
            } catch { if ($try -eq 20) { throw }; Start-Sleep -Milliseconds 500 }
        }
        $moved += $item.Name
        Move-Item -LiteralPath $item.FullName -Destination $target
    }
} catch {
    foreach ($name in $moved) {
        $target = Join-Path $AppDir $name
        $old = Join-Path $backup $name
        if (Test-Path -LiteralPath $old) {
            if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
            Move-Item -LiteralPath $old -Destination $target
        }
    }
}
Start-Process -FilePath (Join-Path $AppDir 'VOVOCI.exe') -WorkingDirectory $AppDir
Start-Sleep -Seconds 2
Remove-Item -LiteralPath $backup, $Staged -Recurse -Force -ErrorAction SilentlyContinue
"""

_INSTALLER_SCRIPT = r"""
param([int]$AppPid, [string]$AppDir, [string]$Staged)
try { Wait-Process -Id $AppPid -Timeout 20 -ErrorAction Stop } catch {}
# Close a copy that did not end by itself; its settings are already saved.
Get-Process -Id $AppPid -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq 'VOVOCI' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Process -FilePath $Staged -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$AppDir`"" -Wait
Start-Process -FilePath (Join-Path $AppDir 'VOVOCI.exe') -WorkingDirectory $AppDir
Remove-Item -LiteralPath $Staged -Force -ErrorAction SilentlyContinue
"""


def install_kind(app_dir: Path) -> str:
    """Return "installer", "portable", or "manual" when this copy cannot update itself."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return "manual"
    return "installer" if (app_dir / "unins000.exe").exists() else "portable"


def pick_asset(assets: list[dict], kind: str) -> dict | None:
    """Find the release file for this kind of installation; it must have a checksum to verify."""
    prefix, suffix = {"installer": ("VOVOCI-Setup-", ".exe"), "portable": ("VOVOCI-portable-", ".zip")}.get(kind, ("", ""))
    if not prefix:
        return None
    for asset in assets:
        name = str(asset.get("name", ""))
        url = str(asset.get("browser_download_url", ""))
        digest = str(asset.get("digest") or "")
        if name.startswith(prefix) and name.endswith(suffix) and digest.startswith("sha256:") and url.startswith(RELEASE_URL_PREFIX):
            return asset
    return None


def download(asset: dict, folder: Path, progress: Callable[[int], None]) -> Path:
    """Download a release file and check its SHA-256 before anything uses it."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / Path(asset["name"]).name
    total = int(asset.get("size") or 0)
    digest, received, last = hashlib.sha256(), 0, -1
    with request.urlopen(asset["browser_download_url"], timeout=30) as response, open(target, "wb") as output:
        while chunk := response.read(1 << 18):
            output.write(chunk)
            digest.update(chunk)
            received += len(chunk)
            percent = min(100, received * 100 // total) if total else 0
            if percent != last:
                last = percent
                progress(percent)
    if digest.hexdigest() != asset["digest"].split(":", 1)[1].lower():
        target.unlink(missing_ok=True)
        raise RuntimeError("The downloaded file does not match its checksum")
    return target


def prepare(package: Path, kind: str, app_dir: Path) -> Path:
    """Unpack a portable release; return what the restart script has to put in place."""
    if kind == "installer":
        return package
    staged = package.parent / "staged"
    shutil.rmtree(staged, ignore_errors=True)
    with zipfile.ZipFile(package) as archive:
        archive.extractall(staged)
    package.unlink(missing_ok=True)
    if not (staged / APP_EXE).is_file():
        raise RuntimeError(f"{APP_EXE} is missing from the download")
    probe = app_dir / ".update-write-test"
    probe.touch()
    probe.unlink()
    return staged


def restart_into(staged: Path, kind: str, app_dir: Path) -> None:
    """Start the script that swaps the files once this process has ended."""
    import os

    script = staged.parent / "apply-update.ps1"
    script.write_text(_INSTALLER_SCRIPT if kind == "installer" else _PORTABLE_SCRIPT, encoding="utf-8-sig")
    # PyInstaller's own variables would make the new version reuse this one's files.
    env = {key: value for key, value in os.environ.items() if not key.startswith(("_PYI", "_MEI"))}
    subprocess.Popen(
        [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(script),
            "-AppPid", str(os.getpid()), "-AppDir", str(app_dir), "-Staged", str(staged),
        ],
        env=env,
        cwd=str(staged.parent),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        close_fds=True,
    )
