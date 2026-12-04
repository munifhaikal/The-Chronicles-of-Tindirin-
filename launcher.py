"""One-click launcher for Chronicles of Tindirin: prepares SQLite DB, starts local server, opens browser."""

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

ROOT_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from twenty import api, crypto, db, settings


def _pick_port(host: str, preferred: int = 8401) -> int:
    """Use preferred port if free on host; otherwise ask the OS for an ephemeral port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if probe.connect_ex((host, preferred)) != 0:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as bind_test:
                    bind_test.bind((host, preferred))
                    return preferred
            except OSError:
                pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def _open_browser_when_ready(host: str, port: int) -> None:
    url = f"http://{host}:{port}"
    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if probe.connect_ex((host, port)) == 0:
                webbrowser.open(url)
                return
        time.sleep(0.15)


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch Chronicles of Tindirin.")
    parser.add_argument(
        "--port",
        type=int,
        default=int(settings.optional_setting("API_PORT", "8401") or "8401"),
        help="Preferred local port (falls back to any free port on 127.0.0.1).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the web browser automatically.",
    )
    args = parser.parse_args()

    host = "127.0.0.1"
    crypto.ensure_privacy_key()
    db.ensure_database()
    port = _pick_port(host, args.port)
    url = f"http://{host}:{port}"

    print(f"Chronicles of Tindirin is starting on {url}")
    print(f"Player data folder: {settings.get_data_dir()}")
    print("Close this window (or press Ctrl+C) to stop the server.")

    if not args.no_browser:
        threading.Thread(
            target=_open_browser_when_ready, args=(host, port), daemon=True
        ).start()

    uvicorn.run(
        api.app,
        host=host,
        port=port,
        log_level=os.environ.get("UVICORN_LOG_LEVEL", "warning"),
    )


if __name__ == "__main__":
    main()
