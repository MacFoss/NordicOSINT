from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.maigret_options import MaigretOptions


class SearchCategory(str, Enum):
    MARKETPLACE = "marketplace"
    SOCIAL_MEDIA = "social_media"
    DIRECTORY = "directory"
    WEB_SEARCH = "web_search"
    DATA_BREACH = "data_breach"
    PHONE = "phone"
    EMAIL = "email"
    ACCOUNT_PROBE = "account_probe"
    USERNAME_PROBE = "username_probe"
    REGISTRY = "registry"
    LEGAL = "legal"
    IMAGE = "image"
    VIDEO = "video"
    CONTACT_DISCOVERY = "contact_discovery"


class ResultType(str, Enum):
    """Skiller bekreftede funn fra manuelle søkelenker og metadata."""
    FINDING = "finding"
    LINK = "link"
    PROBE_SUMMARY = "probe_summary"
    METADATA = "metadata"
    ERROR = "error"


class SearchResult(BaseModel):
    source: str
    category: SearchCategory
    title: str
    description: str
    result_type: ResultType = ResultType.LINK
    url: Optional[str] = None
    query_used: Optional[str] = None
    data: Optional[dict] = None
    confidence: str = "medium"
    snippet: Optional[str] = None


class SessionCookies(BaseModel):
    """Nettleser-cookies for innlogget søk (lim inn fra DevTools)."""
    linkedin: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None


class InvestigationRequest(BaseModel):
    full_name: str = Field(..., min_length=2, description="Fullt navn på personen")
    email: Optional[EmailStr] = None
    emails: list[EmailStr] = Field(default_factory=list, description="Flere e-postadresser")
    phone: Optional[str] = None
    phones: list[str] = Field(default_factory=list, description="Flere telefonnummer")
    consent_confirmed: bool = Field(
        ...,
        description="Bekreftelse på at kandidaten har gitt skriftlig samtykke",
    )
    notes: Optional[str] = None
    sessions: Optional[SessionCookies] = None
    maigret: Optional[MaigretOptions] = None

    def all_emails(self) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ([str(self.email)] if self.email else []) + [str(e) for e in self.emails]:
            value = raw.strip()
            key = value.lower()
            if value and key not in seen:
                seen.add(key)
                out.append(value)
        return out

    def all_phones(self) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ([self.phone] if self.phone else []) + list(self.phones):
            value = (raw or "").strip()
            key = "".join(ch for ch in value if ch.isdigit())
            if value and key not in seen:
                seen.add(key)
                out.append(value)
        return out

    def primary_email(self) -> Optional[str]:
        emails = self.all_emails()
        return emails[0] if emails else None

    def primary_phone(self) -> Optional[str]:
        phones = self.all_phones()
        return phones[0] if phones else None

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("consent_confirmed")
    @classmethod
    def require_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Skriftlig samtykke fra kandidaten er påkrevd")
        return v


class InvestigationResponse(BaseModel):
    investigation_id: str
    timestamp: datetime
    subject: dict
    results: list[SearchResult]
    findings: list[SearchResult]
    summary: dict
    consent_logged: bool = True
    log_file: Optional[str] = None
