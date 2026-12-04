"""Instale a pasta da skill em um agente a partir de um clone ou ZIP extraído."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path(".agents/skills"), help="Pasta de skills do agente.")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    target = args.target.expanduser().resolve() / source.name
    if target.exists() or target.is_symlink():
        if target.resolve() == source:
            print(f"Skill disponível em {target}")
            return
        parser.error(f"já existe uma skill em {target}. Use outro destino ou atualize a instalação existente.")
    if source in target.parents:
        parser.error("o destino deve ficar fora da pasta de origem")

    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent, prefix=".saberes-install-") as temp:
        staging = Path(temp) / source.name
        staging.mkdir()
        for filename in ("SKILL.md", "requirements.txt"):
            shutil.copy2(source / filename, staging / filename)
        for directory in ("scripts", "references", "assets", "agents"):
            if (source / directory).is_dir():
                shutil.copytree(
                    source / directory, staging / directory,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
        staging.rename(target)
    print(f"Skill instalada em {target}")


if __name__ == "__main__":
    main()
