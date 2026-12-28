from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import logging
import os
import threading
import time
import webbrowser

import uvicorn

from app.runtime_config import get_runtime_paths


def _open_browser(url: str) -> None:
    time.sleep(2)
    webbrowser.open(url)


def main() -> None:
    paths = get_runtime_paths()
    log_path = paths.log_file
    if log_path is None:
        raise RuntimeError("Start the Windows launcher from a packaged ChatArchive build.")
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_file = log_path.open("w", buffering=1, encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"ChatArchive cannot open its log at {log_path}.") from exc

    # A windowed executable has no console streams. Set them up before importing
    # the app so configuration and database errors have a visible recovery path.
    with log_file, redirect_stdout(log_file), redirect_stderr(log_file):
        logging.basicConfig(stream=log_file, level=logging.INFO)
        try:
            from app.main import app

            threading.Thread(
                target=_open_browser, args=("http://localhost:8000",), daemon=True
            ).start()
            uvicorn.run(
                app,
                host=os.environ.get("CHATARCHIVE_HOST", "127.0.0.1"),
                port=8000,
                reload=False,
                log_config=None,
            )
        except Exception:
            logging.error("ChatArchive could not start. Check the configuration at %s.", paths.env_file)
            raise


if __name__ == "__main__":
    main()
