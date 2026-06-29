import httpx

from app.config import settings
from app.models.investigation import InvestigationRequest, ResultType, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule


class GoogleCSEModule(BaseSearchModule):
    """Google Custom Search Engine — automatisk nettsøk."""

    name = "google_cse"
    description = "Automatisert Google-søk via Custom Search API"

    API_URL = "https://www.googleapis.com/customsearch/v1"

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        if not settings.google_cse_api_key or not settings.google_cse_id:
            return []

        queries = [f'"{request.full_name}"']
        for email in request.all_emails():
            queries.append(f'"{request.full_name}" {email}')
        for phone in request.all_phones():
            queries.append(f'"{request.full_name}" {phone}')

        results: list[SearchResult] = []

        async with httpx.AsyncClient(timeout=15.0) as client:
            for query in queries:
                response = await client.get(
                    self.API_URL,
                    params={
                        "key": settings.google_cse_api_key,
                        "cx": settings.google_cse_id,
                        "q": query,
                        "num": 5,
                    },
                )
                if response.status_code != 200:
                    continue

                items = response.json().get("items", [])
                for item in items:
                    results.append(
                        SearchResult(
                            source="Google CSE",
                            category=SearchCategory.WEB_SEARCH,
                            result_type=ResultType.FINDING,
                            title=item.get("title", "Treff"),
                            description=item.get("snippet", ""),
                            snippet=item.get("snippet", ""),
                            url=item.get("link"),
                            query_used=query,
                            confidence="medium",
                        )
                    )

        return results
