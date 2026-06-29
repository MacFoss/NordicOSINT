import json
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.investigation import SessionCookies


class SessionStore:
    """Lagrer nettleser-cookies lokalt for innloggede søk."""

    def __init__(self):
        self.path = Path(settings.session_file)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> SessionCookies:
        if not self.path.exists():
            return SessionCookies()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return SessionCookies(**data)

    def save(self, sessions: SessionCookies) -> None:
        self.path.write_text(
            sessions.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def merge(
        self, request_sessions: Optional[SessionCookies]
    ) -> SessionCookies:
        stored = self.load()
        if not request_sessions:
            return stored
        return SessionCookies(
            linkedin=request_sessions.linkedin or stored.linkedin,
            facebook=request_sessions.facebook or stored.facebook,
            instagram=request_sessions.instagram or stored.instagram,
        )

    def cookie_header(self, platform: str) -> Optional[str]:
        sessions = self.load()
        raw = getattr(sessions, platform, None)
        return raw if raw else None


session_store = SessionStore()
