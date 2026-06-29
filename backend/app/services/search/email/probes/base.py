import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

import httpx


class ProbeStatus(str, Enum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    RATE_LIMITED = "rate_limited"
    ERROR = "error"


CHROME_USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
]


def chrome_headers(**extra: str) -> dict[str, str]:
    headers = {
        "User-Agent": random.choice(CHROME_USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "nb-NO,nb;q=0.9,en-US;q=0.8,en;q=0.7",
        "DNT": "1",
        "Connection": "keep-alive",
    }
    headers.update(extra)
    return headers


@dataclass
class ProbeResult:
    service: str
    domain: str
    status: ProbeStatus
    method: str
    profile_url: Optional[str] = None
    recovery_hint: Optional[str] = None
    phone_hint: Optional[str] = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def exists(self) -> bool:
        return self.status == ProbeStatus.FOUND


ProbeChecker = "async def checker(email: str, client: httpx.AsyncClient) -> ProbeResult"


def found(service: str, domain: str, method: str, **kwargs) -> ProbeResult:
    return ProbeResult(service, domain, ProbeStatus.FOUND, method, **kwargs)


def not_found(service: str, domain: str, method: str, **kwargs) -> ProbeResult:
    return ProbeResult(service, domain, ProbeStatus.NOT_FOUND, method, **kwargs)


def rate_limited(service: str, domain: str, method: str, **kwargs) -> ProbeResult:
    return ProbeResult(service, domain, ProbeStatus.RATE_LIMITED, method, **kwargs)


def error(service: str, domain: str, method: str, **kwargs) -> ProbeResult:
    return ProbeResult(service, domain, ProbeStatus.ERROR, method, **kwargs)
