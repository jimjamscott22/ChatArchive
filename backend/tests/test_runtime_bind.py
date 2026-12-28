import os
import subprocess
import sys
from threading import Event
from types import ModuleType

import pytest

from app.runtime_config import resolve_bind_host
import windows_launcher


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "127.0.0.1"),
        ("localhost", "127.0.0.1"),
        ("127.1.2.3", "127.1.2.3"),
        ("::1", "::1"),
        ("0:0:0:0:0:0:0:1", "::1"),
    ],
)
def test_accepts_default_and_loopback_hosts(value, expected):
    assert resolve_bind_host(value) == expected


@pytest.mark.parametrize(
    "value", ["0.0.0.0", "::", "192.0.2.2", "2001:db8::1", "archive.example", "::1%lo", ""]
)
def test_rejects_non_loopback_or_invalid_bind_hosts(value):
    with pytest.raises(RuntimeError, match="HTTPS reverse proxy"):
        resolve_bind_host(value)


def test_source_entry_point_rejects_lan_bind_before_app_imports():
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(CHATARCHIVE_HOST="0.0.0.0", PYTHON_DOTENV_DISABLED="1")
    result = subprocess.run(
        [sys.executable, "-m", "app.main"],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode != 0
    assert "HTTPS reverse proxy" in result.stderr
    assert "APP_API_TOKEN must be set" not in result.stderr


def test_frozen_entry_point_rejects_lan_bind_and_logs_to_user_directory(tmp_path):
    user_dir = tmp_path / "ChatArchive"
    user_dir.mkdir()
    (user_dir / ".env").write_text("CHATARCHIVE_HOST=0.0.0.0\n", encoding="utf-8")
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env["LOCALAPPDATA"] = str(tmp_path)
    result = subprocess.run(
        [sys.executable, "-c", "import sys; sys.frozen = True; from windows_launcher import main; main()"],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode != 0
    assert "HTTPS reverse proxy" in result.stderr
    assert "HTTPS reverse proxy" in (user_dir / "chatarchive.log").read_text(encoding="utf-8")


def test_frozen_entry_point_uses_matching_ipv6_bind_and_browser_url(tmp_path, monkeypatch):
    fake_api = ModuleType("app.main")
    fake_api.app = object()
    monkeypatch.setitem(sys.modules, "app.main", fake_api)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("CHATARCHIVE_HOST", "::1")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setattr(windows_launcher.logging, "basicConfig", lambda **kwargs: None)

    opened = Event()
    urls = []

    def open_browser(url):
        urls.append(url)
        opened.set()

    def run(app, **options):
        assert app is fake_api.app
        assert options["host"] == "::1"
        assert options["port"] == 8000
        assert opened.wait(timeout=2)

    monkeypatch.setattr(windows_launcher, "_open_browser", open_browser)
    monkeypatch.setattr(windows_launcher.uvicorn, "run", run)

    windows_launcher.main()

    assert urls == ["http://[::1]:8000"]
    assert (tmp_path / "ChatArchive" / "chatarchive.log").is_file()
