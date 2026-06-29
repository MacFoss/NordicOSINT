"""Per-undersøkelse innstillinger for Maigret."""

from pydantic import BaseModel, Field


class MaigretOptions(BaseModel):
    """Styrer omfang og fokus for Maigret brukernavn-søk."""

    enabled: bool = True
    deep_search: bool = Field(
        default=False,
        description="Dyp søk: 500 høyest rangerte nettsteder i stedet for standard 200",
    )
    all_sites: bool = Field(
        default=False,
        description="Full skanning mot hele Maigret-databasen (3000+, svært tregt)",
    )
    nordic_focus: bool = Field(
        default=False,
        description="Inkluder nordiske land-tagger (no, se, dk, fi) i tillegg til hovedlisten",
    )
    profile_parsing: bool = Field(
        default=True,
        description="Trekk ut bio, navn og lenker fra profilsider",
    )
    max_candidates: int = Field(default=5, ge=1, le=12)
