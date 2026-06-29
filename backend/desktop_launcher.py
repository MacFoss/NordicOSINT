#!/usr/bin/env python3
"""Desktop sidecar — starter FastAPI for Tauri-appen."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def app_data_dir() -> Path:
    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library" / "Application Support" / "Nordic OSINT"
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(home))) / "Nordic OSINT"
    else:
        base = home / ".local" / "share" / "Nordic OSINT"
    for sub in ("logs/investigations", "data", "data/uploads"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    return base


def main() -> None:
    data = app_data_dir()
    os.environ.setdefault("DESKTOP_MODE", "true")
    os.environ.setdefault("LOG_DIR", str(data / "logs" / "investigations"))
    os.environ.setdefault("SESSION_FILE", str(data / "data" / "sessions.json"))
    os.environ.setdefault("MEDIA_UPLOAD_DIR", str(data / "data" / "uploads"))
    os.environ.setdefault(
        "CORS_ORIGINS",
        "tauri://localhost,https://tauri.localhost,http://tauri.localhost,"
        "http://localhost:5173,http://127.0.0.1:5173",
    )

    if getattr(sys, "frozen", False):
        bundle = Path(sys._MEIPASS)
        sys.path.insert(0, str(bundle))
        os.chdir(bundle)

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="info",
    )


if __name__ == "__main__":
    main()
