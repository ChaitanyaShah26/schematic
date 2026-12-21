"""Locate a headless Chromium-family browser and drive it from the command line.

No Python packages are needed: the browser's own CLI renders screenshots,
dumps the DOM after scripts run (used by the layout lint) and prints PDFs.
Set SCHEMATIC_CHROME (or CHROME_PATH) to force a specific binary.
"""
from __future__ import annotations

import glob
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

_CANDIDATES_MAC = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]
_CANDIDATES_WIN = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
_WHICH = ["chrome-headless-shell", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
          "microsoft-edge", "msedge", "chrome"]
_PLAYWRIGHT = [
    "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
    "~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
    "~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
    "~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
    "~/AppData/Local/ms-playwright/chromium-*/chrome-win*/chrome.exe",
]


class BrowserNotFound(RuntimeError):
    pass


def find_browser() -> str:
    for var in ("SCHEMATIC_CHROME", "CHROME_PATH", "PUPPETEER_EXECUTABLE_PATH"):
        if os.environ.get(var) and Path(os.environ[var]).exists():
            return os.environ[var]
    for name in _WHICH:
        hit = shutil.which(name)
        if hit:
            return hit
    for p in _CANDIDATES_MAC if platform.system() == "Darwin" else _CANDIDATES_WIN:
        if Path(p).exists():
            return p
    for pattern in _PLAYWRIGHT:
        hits = sorted(glob.glob(os.path.expanduser(pattern)))
        if hits:
            return hits[-1]
    raise BrowserNotFound(
        "No Chromium-family browser found. Install Google Chrome or Chromium, or run "
        "`npx playwright install chromium`, or set SCHEMATIC_CHROME=/path/to/chrome."
    )


def _run(args: list[str], target: str, timeout: int = 240) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory(prefix="sx-chrome-") as profile:
        cmd = [find_browser(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--mute-audio",
               "--no-first-run", "--disable-extensions", f"--user-data-dir={profile}", *args, target]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def screenshot(src: Path, out: Path, width: int, height: int, scale: float = 2.0, transparent: bool = False) -> None:
    args = [f"--window-size={width},{height}", f"--force-device-scale-factor={scale}",
            "--virtual-time-budget=5000", f"--screenshot={Path(out).resolve()}"]
    if transparent:
        args.append("--default-background-color=00000000")
    res = _run(args, Path(src).resolve().as_uri(), timeout=180)
    if not Path(out).exists():
        raise RuntimeError(f"screenshot failed for {src}:\n{res.stderr[-2000:]}")


def dump_dom(html_file: Path, budget_ms: int = 8000) -> str:
    return _run([f"--virtual-time-budget={budget_ms}", "--dump-dom"], Path(html_file).resolve().as_uri()).stdout


def print_pdf(html_file: Path, out: Path) -> None:
    res = _run(["--virtual-time-budget=6000", "--no-pdf-header-footer", f"--print-to-pdf={Path(out).resolve()}"],
               Path(html_file).resolve().as_uri())
    if not Path(out).exists():
        raise RuntimeError(f"print-to-pdf failed for {html_file}:\n{res.stderr[-2000:]}")
