import os
from pathlib import Path

BUNDLED_BROWSERS = ("chromium", "firefox", "webkit")
CHROMIUM_CHANNELS = ("msedge", "chrome")
BROWSERS = BUNDLED_BROWSERS + CHROMIUM_CHANNELS
RUNTIME_DIR = Path(os.environ.get("SABERES_HOME", Path.home() / ".saberes-cdf")).expanduser().resolve()
VENV_DIR = RUNTIME_DIR / ".venv"
VENV_PYTHON = VENV_DIR / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
