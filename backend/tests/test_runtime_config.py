import os
from pathlib import Path
import sys

import pytest

from app.runtime_config import load_runtime_env, resolve_runtime_paths


def test_source_uses_backend_env_and_console_logging():
    paths = resolve_runtime_paths(frozen=False, local_app_data=None)

    assert paths.env_file == Path(__file__).resolve().parents[1] / ".env"
    assert paths.log_file is None


def test_frozen_uses_per_user_paths(tmp_path):
    paths = resolve_runtime_paths(frozen=True, local_app_data=str(tmp_path))

    assert paths.env_file == tmp_path / "ChatArchive" / ".env"
    assert paths.log_file == tmp_path / "ChatArchive" / "chatarchive.log"


@pytest.mark.parametrize("local_app_data", [None, "", "relative-directory"])
def test_frozen_requires_absolute_local_app_data(local_app_data):
    with pytest.raises(RuntimeError, match="LOCALAPPDATA"):
        resolve_runtime_paths(frozen=True, local_app_data=local_app_data)


def test_frozen_rejects_a_file_in_place_of_the_user_directory(tmp_path):
    (tmp_path / "ChatArchive").touch()

    with pytest.raises(RuntimeError, match="ChatArchive"):
        resolve_runtime_paths(frozen=True, local_app_data=str(tmp_path))


def test_frozen_env_load_uses_only_user_file_and_preserves_process_values(
    tmp_path, monkeypatch
):
    local_app_data = tmp_path / "user-data"
    user_dir = local_app_data / "ChatArchive"
    user_dir.mkdir(parents=True)
    (user_dir / ".env").write_text(
        "CHATARCHIVE_TEST_SOURCE=user-file\nCHATARCHIVE_TEST_PRECEDENCE=file\n",
        encoding="utf-8",
    )
    for name in ("working-directory", "release"):
        folder = tmp_path / name
        folder.mkdir()
        (folder / ".env").write_text("CHATARCHIVE_TEST_DECOY=yes\n", encoding="utf-8")

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "release" / "ChatArchive.exe"))
    monkeypatch.chdir(tmp_path / "working-directory")
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("CHATARCHIVE_TEST_PRECEDENCE", "process")
    for key in ("CHATARCHIVE_TEST_SOURCE", "CHATARCHIVE_TEST_DECOY"):
        monkeypatch.setenv(key, "initial")
        monkeypatch.delenv(key)

    load_runtime_env()

    assert os.environ["CHATARCHIVE_TEST_SOURCE"] == "user-file"
    assert os.environ["CHATARCHIVE_TEST_PRECEDENCE"] == "process"
    assert "CHATARCHIVE_TEST_DECOY" not in os.environ

    (user_dir / ".env").unlink()
    monkeypatch.delenv("CHATARCHIVE_TEST_SOURCE")
    load_runtime_env()
    assert "CHATARCHIVE_TEST_SOURCE" not in os.environ
    assert "CHATARCHIVE_TEST_DECOY" not in os.environ
