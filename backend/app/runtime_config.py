from __future__ import annotations

from dataclasses import dataclass
from ipaddress import ip_address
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


def resolve_bind_host(raw_host: str | None) -> str:
    if raw_host is None or raw_host.lower() == "localhost":
        return "127.0.0.1"

    message = (
        "CHATARCHIVE_HOST must be a loopback address. Remove the setting to use 127.0.0.1. "
        "For LAN access, use a same-host HTTPS reverse proxy."
    )
    try:
        address = ip_address(raw_host)
    except ValueError:
        raise RuntimeError(message) from None
    if not address.is_loopback or "%" in raw_host:
        raise RuntimeError(message)
    return str(address)
