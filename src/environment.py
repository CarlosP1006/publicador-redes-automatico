import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_PATH = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_PATH / ".env")


def env(name: str) -> str:
    value = os.environ.get(name, "")

    if not value:
        raise RuntimeError(f"{name} nao configurado no .env")

    return value


def optional_env(name: str, default: str) -> str:
    return os.environ.get(name, "").strip() or default


def resolve_path(value: str) -> Path:
    path = Path(value)

    return path if path.is_absolute() else ROOT_PATH / path
