from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sys

from dotenv import load_dotenv


@dataclass(frozen=True)
class RuntimePaths:
    env_file: Path
    log_file: Path | None


def resolve_runtime_paths(*, frozen: bool, local_app_data: str | None) -> RuntimePaths:
    if not frozen:
        return RuntimePaths(Path(__file__).resolve().parents[1] / ".env", None)

    app_data = Path(local_app_data or "")
    if not app_data.is_absolute():
        raise RuntimeError("Set LOCALAPPDATA to an absolute user data directory to start ChatArchive.")

    user_dir = app_data / "ChatArchive"
    for directory in (app_data, user_dir):
        if directory.exists() and not directory.is_dir():
            raise RuntimeError(f"ChatArchive needs a user data directory at {directory}.")
    return RuntimePaths(user_dir / ".env", user_dir / "chatarchive.log")


def get_runtime_paths() -> RuntimePaths:
    return resolve_runtime_paths(
        frozen=getattr(sys, "frozen", False),
        local_app_data=os.environ.get("LOCALAPPDATA"),
    )


def load_runtime_env() -> None:
    load_dotenv(dotenv_path=get_runtime_paths().env_file, override=False)
