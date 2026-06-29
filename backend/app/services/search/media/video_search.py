import json
import re
from typing import Optional
from urllib.parse import quote_plus

from app.services.search.url_utils import encode_query_value

import httpx

from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.media.metadata import MediaFile
from app.services.search.base import BaseSearchModule


class VideoSearchModule(BaseSearchModule):
    """Filmsøk på YouTube m.fl. + metadataanalyse av opplastede videoer."""

    name = "video_search"
    description = "Videosøk og metadataanalyse av videofiler"

    SEARCH_LINKS = [
        ("YouTube", "https://www.youtube.com/results?search_query={query}"),
        ("Google Video", "https://www.google.com/search?tbm=vid&q={query}"),
        ("Vimeo", "https://vimeo.com/search?q={query}"),
        ("TikTok (Google)", "https://www.google.com/search?q=site:tiktok.com+@{name}@"),
        ("Dailymotion", "https://www.dailymotion.com/search/{query}"),
        ("NRK TV", "https://tv.nrk.no/sok?q={query}"),
    ]

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
        media_files: Optional[list[MediaFile]] = None,
    ) -> list[SearchResult]:
        from app.services.media.metadata import analyze_media_file

        results: list[SearchResult] = []
        name = request.full_name
        encoded = encode_query_value(name)

        yt_results = await self._search_youtube(name, logger)
        results.extend(yt_results)

        for title, template in self.SEARCH_LINKS:
            if title == "YouTube" and yt_results:
                continue
            url = template.format(query=encoded, name=encoded)
            results.append(
                SearchResult(
                    source=title.split(" ")[0],
                    category=SearchCategory.VIDEO,
                    result_type=ResultType.LINK,
                    title=f"Videosøk: {title}",
                    description=f"Søk etter videoer relatert til «{name}»",
                    url=url,
                    query_used=name,
                    confidence="medium",
                )
            )

        videos = [
            mf for mf in (media_files or [])
            if mf.content_type.startswith("video/") or mf.filename.lower().endswith(
                (".mp4", ".mov", ".avi", ".webm", ".mkv", ".m4v")
            )
        ]

        for mf in videos:
            report = analyze_media_file(mf)
            if logger:
                logger.log_probe(
                    self.name, f"ffprobe/{mf.filename}",
                    status="found" if report.relevant_fields else "ok",
                    extra={"fields": list(report.relevant_fields.keys())},
                )

            meta_lines = [f"{k}: {v}" for k, v in report.relevant_fields.items()]
            snippet = "\n".join(meta_lines) if meta_lines else "Ingen relevant metadata"

            results.append(
                SearchResult(
                    source="Video-metadata",
                    category=SearchCategory.VIDEO,
                    result_type=ResultType.FINDING if report.has_sensitive else ResultType.METADATA,
                    title=f"Metadata: {mf.filename}",
                    description=(
                        f"Analysert video ({report.file_size // 1_048_576} MB). "
                        + ("; ".join(report.sensitive_reasons) if report.sensitive_reasons else "Se detaljer")
                    ),
                    query_used=mf.filename,
                    snippet=snippet,
                    data={
                        "relevant_fields": report.relevant_fields,
                        "all_metadata": report.all_metadata,
                        "sensitive_reasons": report.sensitive_reasons,
                    },
                    confidence="high" if report.has_sensitive else "medium",
                )
            )

        return results

    async def _search_youtube(
        self, name: str, logger: Optional[InvestigationLogger]
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        encoded = quote_plus(name)

        try:
            async with httpx.AsyncClient(
                timeout=15.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; NordicOSINT/1.0)",
                    "Accept-Language": "nb-NO,nb;q=0.9",
                },
            ) as client:
                r = await client.get(
                    "https://www.youtube.com/results",
                    params={"search_query": name},
                )
                if logger:
                    logger.log_probe(
                        self.name, "youtube",
                        status="ok" if r.status_code == 200 else "error",
                        http_status=r.status_code,
                    )

                if r.status_code != 200:
                    return results

                videos = self._parse_youtube(r.text)
                for vid in videos[:8]:
                    results.append(
                        SearchResult(
                            source="YouTube",
                            category=SearchCategory.VIDEO,
                            result_type=ResultType.FINDING,
                            title=vid["title"][:120],
                            description=vid.get("channel", "YouTube-video"),
                            url=vid["url"],
                            snippet=vid.get("description", "")[:300] or None,
                            query_used=name,
                            data=vid,
                            confidence="medium",
                        )
                    )

                if not videos:
                    results.append(
                        SearchResult(
                            source="YouTube",
                            category=SearchCategory.VIDEO,
                            result_type=ResultType.METADATA,
                            title="Ingen YouTube-treff parsert",
                            description=f"Søk manuelt etter «{name}»",
                            url=f"https://www.youtube.com/results?search_query={encoded}",
                            query_used=name,
                            confidence="low",
                        )
                    )

        except Exception as exc:
            if logger:
                logger.log_probe(self.name, "youtube", status="error", error=str(exc))

        return results

    def _parse_youtube(self, html: str) -> list[dict]:
        videos: list[dict] = []
        match = re.search(r"var ytInitialData = ({.*?});</script>", html)
        if not match:
            match = re.search(r"ytInitialData\s*=\s*({.*?});", html)
        if not match:
            return videos

        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            return videos

        def walk(obj):
            if isinstance(obj, dict):
                renderer = obj.get("videoRenderer")
                if renderer:
                    vid_id = renderer.get("videoId")
                    title_runs = renderer.get("title", {}).get("runs", [])
                    title = title_runs[0]["text"] if title_runs else ""
                    channel_runs = (
                        renderer.get("ownerText", {}).get("runs")
                        or renderer.get("shortBylineText", {}).get("runs", [])
                    )
                    channel = channel_runs[0]["text"] if channel_runs else ""
                    desc_snippet = renderer.get("descriptionSnippet", {}).get("runs", [])
                    desc = desc_snippet[0]["text"] if desc_snippet else ""
                    if vid_id and title:
                        videos.append({
                            "video_id": vid_id,
                            "title": title,
                            "channel": channel,
                            "description": desc,
                            "url": f"https://www.youtube.com/watch?v={vid_id}",
                        })
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(data)
        seen: set[str] = set()
        unique = []
        for v in videos:
            if v["video_id"] not in seen:
                seen.add(v["video_id"])
                unique.append(v)
        return unique
