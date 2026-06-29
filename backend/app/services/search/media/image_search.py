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


class ImageSearchModule(BaseSearchModule):
    """Bildesøk på tvers av tjenester + metadataanalyse av opplastede bilder."""

    name = "image_search"
    description = "Bildesøk (navn/reverse) og EXIF-metadataanalyse"

    REVERSE_SERVICES = [
        ("Google Lens", "https://lens.google.com/uploadbyurl?url={url}"),
        ("TinEye", "https://tineye.com/search?url={url}"),
        ("Yandex Images", "https://yandex.com/images/search?rpt=imageview&url={url}"),
        ("Bing Visual Search", "https://www.bing.com/images/search?view=detailv2&iss=sbi&form=SBIVSP&sbisrc=UrlPaste&q=imgurl:{url}"),
    ]

    NAME_SERVICES = [
        ("Google Bilder", "https://www.google.com/search?tbm=isch&q={query}"),
        ("Yandex Bilder", "https://yandex.com/images/search?text={query}"),
        ("Bing Bilder", "https://www.bing.com/images/search?q={query}"),
        ("Flickr", "https://www.flickr.com/search/?text={query}"),
        ("Instagram (Google)", "https://www.google.com/search?tbm=isch&q=site:instagram.com+@{query}@"),
        ("Facebook (Google)", "https://www.google.com/search?tbm=isch&q=site:facebook.com+@{query}@"),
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

        for title, template in self.NAME_SERVICES:
            url = template.format(query=encoded, url="")
            results.append(
                SearchResult(
                    source=title.split(" ")[0],
                    category=SearchCategory.IMAGE,
                    result_type=ResultType.LINK,
                    title=f"Bildesøk: {title}",
                    description=f"Søk etter bilder relatert til «{name}»",
                    url=url,
                    query_used=name,
                    confidence="medium",
                )
            )

        images = [
            mf for mf in (media_files or [])
            if mf.content_type.startswith("image/") or mf.filename.lower().endswith(
                (".jpg", ".jpeg", ".png", ".webp", ".heic", ".tiff")
            )
        ]

        for mf in images:
            report = analyze_media_file(mf)
            if logger:
                logger.log_probe(
                    self.name, f"exif/{mf.filename}",
                    status="found" if report.has_sensitive else "ok",
                    extra={"relevant": list(report.relevant_fields.keys())},
                )

            meta_lines = []
            for k, v in report.relevant_fields.items():
                meta_lines.append(f"{k}: {v}")
            snippet = "\n".join(meta_lines) if meta_lines else "Ingen relevant metadata"

            results.append(
                SearchResult(
                    source="EXIF-analyse",
                    category=SearchCategory.IMAGE,
                    result_type=ResultType.FINDING if report.has_sensitive else ResultType.METADATA,
                    title=f"Metadata: {mf.filename}",
                    description=(
                        f"{'Relevant metadata funnet' if report.has_sensitive else 'Ingen sensitiv metadata'}. "
                        + "; ".join(report.sensitive_reasons)
                        if report.sensitive_reasons
                        else f"Analysert bilde ({report.file_size // 1024} KB)"
                    ),
                    query_used=mf.filename,
                    snippet=snippet,
                    data={
                        "relevant_fields": report.relevant_fields,
                        "all_metadata": report.all_metadata,
                        "sensitive_reasons": report.sensitive_reasons,
                        "file_size": report.file_size,
                    },
                    confidence="high" if report.has_sensitive else "medium",
                )
            )

            for svc, template in self.REVERSE_SERVICES:
                results.append(
                    SearchResult(
                        source=svc,
                        category=SearchCategory.IMAGE,
                        result_type=ResultType.LINK,
                        title=f"Reverse bildesøk: {svc}",
                        description=(
                            f"Last opp «{mf.filename}» manuelt på {svc} "
                            f"(automatisk opplasting krever API)"
                        ),
                        url=template.format(url=quote_plus(f"file://{mf.filename}")),
                        query_used=mf.filename,
                        confidence="low",
                    )
                )

        if not images:
            results.append(
                SearchResult(
                    source="Bildesøk",
                    category=SearchCategory.IMAGE,
                    result_type=ResultType.METADATA,
                    title="Ingen bilder lastet opp",
                    description=(
                        "Last opp bilder (JPG, PNG) for EXIF-metadataanalyse "
                        "og reverse bildesøk"
                    ),
                    confidence="low",
                )
            )

        return results
