"""Prepare o ambiente Python e os navegadores da skill."""

import argparse
import subprocess
import sys
import venv
from pathlib import Path

from runtime_config import BROWSERS, BUNDLED_BROWSERS, VENV_DIR, VENV_PYTHON


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", choices=BROWSERS, action="append", help="Repita para instalar mais de um motor.")
    parser.add_argument("--with-deps", action="store_true", help="Inclui dependências de sistema do Playwright no Linux.")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("use Python 3.10 ou posterior")
    if args.with_deps and sys.platform != "linux":
        parser.error("--with-deps é uma opção para Linux")

    requirements = Path(__file__).resolve().parents[1] / "requirements.txt"
    browsers = args.browser or ["chromium"]
    bundled = [name for name in BUNDLED_BROWSERS if name in browsers]
    try:
        if not (VENV_DIR / "pyvenv.cfg").is_file() or not VENV_PYTHON.is_file():
            venv.EnvBuilder(with_pip=True).create(VENV_DIR)
        subprocess.run([str(VENV_PYTHON), "-m", "pip", "install", "-r", str(requirements)], check=True)
        if bundled:
            flags = ["--with-deps"] if args.with_deps else []
            subprocess.run([str(VENV_PYTHON), "-m", "playwright", "install", *flags, *bundled], check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Falha ao preparar o ambiente: {error}\n")

    print(f"Python da skill: {VENV_PYTHON}")


if __name__ == "__main__":
    main()
