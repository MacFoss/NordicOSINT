"""Maigret-motoren — laster site-database og kjører async brukernavn-søk."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import maigret
from maigret import search as maigret_search
from maigret.sites import MaigretDatabase

from app.config import settings
from app.models.maigret_options import MaigretOptions

_maigret_logger = logging.getLogger("maigret.nordic_osint")
_maigret_logger.setLevel(logging.WARNING)

NORDIC_TAGS = ("no", "se", "dk", "fi")


@dataclass(frozen=True)
class MaigretRunConfig:
    top_sites: int
    all_sites: bool
    excluded_tags: tuple[str, ...]
    extra_tags: tuple[str, ...]
    nordic_focus: bool
    parsing_enabled: bool
    max_connections: int
    timeout: float
    retries: int


@lru_cache(maxsize=1)
def _load_database() -> MaigretDatabase:
    data_path = Path(maigret.__file__).parent / "resources" / "data.json"
    return MaigretDatabase().load_from_path(str(data_path))


def resolve_config(options: MaigretOptions | None) -> MaigretRunConfig:
    opts = options or MaigretOptions()
    if opts.all_sites:
        top = 10_000
        all_sites = True
    elif opts.deep_search:
        top = 500
        all_sites = False
    else:
        top = settings.maigret_top_sites
        all_sites = False

    extra_tags: tuple[str, ...] = ()
    if opts.nordic_focus:
        extra_tags = NORDIC_TAGS

    return MaigretRunConfig(
        top_sites=top,
        all_sites=all_sites,
        excluded_tags=tuple(settings.maigret_excluded_tags),
        extra_tags=extra_tags,
        nordic_focus=opts.nordic_focus,
        parsing_enabled=opts.profile_parsing,
        max_connections=settings.maigret_max_connections,
        timeout=settings.maigret_timeout,
        retries=settings.maigret_retries,
    )


@lru_cache(maxsize=16)
def get_site_dict(
    top: int,
    excluded_tags: tuple[str, ...],
    extra_tags: tuple[str, ...],
    all_sites: bool,
    nordic_focus: bool,
) -> dict[str, Any]:
    db = _load_database()
    if all_sites:
        merged = db.ranked_sites_dict(
            top=top,
            excluded_tags=list(excluded_tags),
            disabled=False,
        )
    else:
        merged = db.ranked_sites_dict(
            top=top,
            excluded_tags=list(excluded_tags),
            disabled=False,
        )

    if nordic_focus and extra_tags:
        nordic = db.ranked_sites_dict(
            top=500,
            tags=list(extra_tags),
            excluded_tags=list(excluded_tags),
            disabled=False,
        )
        merged = {**merged, **nordic}

    return merged


def site_dict_for_config(config: MaigretRunConfig) -> dict[str, Any]:
    return get_site_dict(
        config.top_sites,
        config.excluded_tags,
        config.extra_tags,
        config.all_sites,
        config.nordic_focus,
    )


def site_count_for_config(config: MaigretRunConfig) -> int:
    return len(site_dict_for_config(config))


async def search_username(
    username: str,
    config: MaigretRunConfig,
) -> dict[str, Any]:
    sites = site_dict_for_config(config)
    return await maigret_search(
        username=username,
        site_dict=sites,
        logger=_maigret_logger,
        timeout=int(config.timeout),
        is_parsing_enabled=config.parsing_enabled,
        max_connections=config.max_connections,
        no_progressbar=True,
        retries=config.retries,
    )


def is_claimed(result_entry: dict[str, Any]) -> bool:
    status = result_entry.get("status")
    if status is None:
        return False
    if hasattr(status, "is_found"):
        return bool(status.is_found())
    return False


def profile_snippet(result_entry: dict[str, Any]) -> str | None:
    status = result_entry.get("status")
    if not status:
        return None
    ids_data = getattr(status, "ids_data", None) or {}
    if not isinstance(ids_data, dict):
        return None
    parts: list[str] = []
    for key in ("fullname", "bio", "location", "country", "email", "phone"):
        val = ids_data.get(key)
        if val and isinstance(val, str) and val.strip():
            parts.append(f"{key}: {val.strip()[:120]}")
    return " · ".join(parts[:4]) if parts else None


def serialize_ids_data(result_entry: dict[str, Any]) -> dict[str, Any]:
    status = result_entry.get("status")
    if not status:
        return {}
    ids_data = getattr(status, "ids_data", None) or {}
    if not isinstance(ids_data, dict):
        return {}
    out: dict[str, Any] = {}
    for k, v in ids_data.items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
        elif isinstance(v, list):
            out[k] = [str(x) for x in v[:10]]
        else:
            out[k] = str(v)[:200]
    return out
