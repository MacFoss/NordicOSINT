"""Maigret brukernavn-søk — 3000+ nettsteder med profiluttrekk."""

from __future__ import annotations

from typing import Optional

from app.config import settings
from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.models.maigret_options import MaigretOptions
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import username_candidates

from . import maigret_engine


class MaigretProbeModule(BaseSearchModule):
    """
    Integrert Maigret (soxoj/maigret).

    Omfang styres per undersøkelse via ``request.maigret`` (dyp søk, nordisk fokus).
    """

    name = "maigret"
    description = (
        "Maigret: brukernavn på 3000+ nettsteder med profiluttrekk "
        "(konfigurerbart i UI)"
    )

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        opts: MaigretOptions = request.maigret or MaigretOptions()

        if not settings.maigret_enabled or not opts.enabled:
            return [
                SearchResult(
                    source="Maigret",
                    category=SearchCategory.USERNAME_PROBE,
                    result_type=ResultType.METADATA,
                    title="Maigret deaktivert",
                    description="Maigret er slått av for denne undersøkelsen.",
                    confidence="low",
                )
            ]

        config = maigret_engine.resolve_config(opts)
        candidates = username_candidates(
            request.full_name,
            request.primary_email(),
            request.primary_phone(),
            emails=request.all_emails(),
            phones=request.all_phones(),
        )[: opts.max_candidates]

        if not candidates:
            return []

        sites_checked = maigret_engine.site_count_for_config(config)
        scope_label = (
            "alle nettsteder"
            if config.all_sites
            else f"topp {config.top_sites}"
            + (" + nordisk" if config.nordic_focus else "")
        )

        hits: list[tuple[str, str, dict]] = []
        errors = 0

        for username in candidates:
            try:
                raw = await maigret_engine.search_username(username, config)
            except Exception as exc:
                errors += 1
                if logger:
                    logger.log_probe(
                        self.name,
                        f"candidate/{username}",
                        status="error",
                        error=str(exc),
                    )
                continue

            for site_name, entry in raw.items():
                if not maigret_engine.is_claimed(entry):
                    continue
                url = entry.get("url_user") or ""
                if not url:
                    status = entry.get("status")
                    url = getattr(status, "site_url_user", "") if status else ""
                if logger:
                    logger.log_probe(
                        self.name,
                        site_name,
                        status="found",
                        http_status=entry.get("http_status"),
                        extra={"username": username, "url": url},
                    )
                hits.append((username, site_name, entry))

        seen_urls: set[str] = set()
        unique_hits: list[tuple[str, str, dict]] = []
        for username, site_name, entry in hits:
            url = entry.get("url_user") or ""
            if not url:
                status = entry.get("status")
                url = getattr(status, "site_url_user", "") if status else ""
            key = url.lower().rstrip("/")
            if key and key in seen_urls:
                continue
            if key:
                seen_urls.add(key)
            unique_hits.append((username, site_name, entry))

        results: list[SearchResult] = []

        results.append(
            SearchResult(
                source="Maigret",
                category=SearchCategory.USERNAME_PROBE,
                result_type=ResultType.PROBE_SUMMARY,
                title=f"Maigret — {len(unique_hits)} profiler funnet",
                description=(
                    f"Testet {len(candidates)} brukernavn mot {sites_checked} "
                    f"nettsteder ({scope_label})."
                    + (f" {errors} kandidat(er) feilet." if errors else "")
                ),
                query_used=", ".join(candidates),
                data={
                    "engine": "maigret",
                    "candidates": candidates,
                    "sites_checked": sites_checked,
                    "hits": len(unique_hits),
                    "deep_search": opts.deep_search,
                    "all_sites": opts.all_sites,
                    "nordic_focus": opts.nordic_focus,
                    "parsing_enabled": config.parsing_enabled,
                },
                confidence="high" if unique_hits else "medium",
            )
        )

        for username, site_name, entry in unique_hits:
            url = entry.get("url_user") or ""
            status = entry.get("status")
            if not url and status:
                url = getattr(status, "site_url_user", "")

            ids_data = maigret_engine.serialize_ids_data(entry)
            snippet = maigret_engine.profile_snippet(entry)
            tags = getattr(status, "tags", []) if status else []

            results.append(
                SearchResult(
                    source=site_name,
                    category=SearchCategory.USERNAME_PROBE,
                    result_type=ResultType.FINDING,
                    title=f"Profil funnet: {site_name}",
                    description=(
                        f"Brukernavn «{username}» har offentlig profil på {site_name}"
                    ),
                    url=url or None,
                    query_used=username,
                    snippet=snippet,
                    data={
                        "engine": "maigret",
                        "site": site_name,
                        "tags": list(tags)[:8] if tags else [],
                        "profile": ids_data,
                        "http_status": entry.get("http_status"),
                    },
                    confidence="high",
                )
            )

        return results
