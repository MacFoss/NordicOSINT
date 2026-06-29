import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import settings

_file_logger = logging.getLogger("nordic_osint.investigation")


class InvestigationLogger:
    """Skriver detaljert JSONL-logg per undersøkelse for feilsøking."""

    def __init__(self, investigation_id: str):
        self.investigation_id = investigation_id
        self.log_dir = Path(settings.log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / f"{investigation_id}.jsonl"
        self._ensure_file_logger()

    def _ensure_file_logger(self) -> None:
        if not _file_logger.handlers:
            handler = logging.FileHandler(
                self.log_dir / "investigations.log", encoding="utf-8"
            )
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            )
            _file_logger.addHandler(handler)
            _file_logger.setLevel(logging.DEBUG)

    def log_event(self, event: str, **payload: Any) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "investigation_id": self.investigation_id,
            "event": event,
            **payload,
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        _file_logger.info("%s | %s", self.investigation_id[:8], event)

    def log_module_start(self, module: str) -> None:
        self.log_event("module_start", module=module)

    def log_module_end(self, module: str, result_count: int, duration_ms: float) -> None:
        self.log_event(
            "module_end",
            module=module,
            result_count=result_count,
            duration_ms=round(duration_ms, 1),
        )

    def log_probe(
        self,
        module: str,
        service: str,
        *,
        status: str,
        http_status: Optional[int] = None,
        response_preview: Optional[str] = None,
        error: Optional[str] = None,
        extra: Optional[dict] = None,
    ) -> None:
        self.log_event(
            "probe_response",
            module=module,
            service=service,
            status=status,
            http_status=http_status,
            response_preview=(response_preview or "")[:500],
            error=error,
            extra=extra,
        )

    def log_module_error(self, module: str, error: str) -> None:
        self.log_event("module_error", module=module, error=error)

    @property
    def relative_path(self) -> str:
        return str(self.log_path)
