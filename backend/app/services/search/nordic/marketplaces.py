from urllib.parse import quote_plus

from app.models.investigation import InvestigationRequest, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import profile_search_queries


class NordicMarketplaceSearch(BaseSearchModule):
    """Genererer søk på nordiske markedsplasser."""

    name = "nordic_marketplaces"
    description = "Finn.no, Blocket, DBA, Tori.fi og andre nordiske markedsplasser"

    MARKETPLACES = [
        {
            "source": "Finn.no",
            "country": "NO",
            "url_template": "https://www.finn.no/search.html?q={query}",
        },
        {
            "source": "Finn Bedrift",
            "country": "NO",
            "url_template": "https://www.finn.no/bedrift/search.html?q={query}",
        },
        {
            "source": "Blocket",
            "country": "SE",
            "url_template": "https://www.blocket.se/annonser/hela_sverige?q={query}",
        },
        {
            "source": "DBA.dk",
            "country": "DK",
            "url_template": "https://www.dba.dk/soeg/?soeg={query}",
        },
        {
            "source": "Tori.fi",
            "country": "FI",
            "url_template": "https://www.tori.fi/find/?q={query}",
        },
        {
            "source": "Facebook Marketplace",
            "country": "Norden",
            "url_template": "https://www.facebook.com/marketplace/search/?query={query}",
        },
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        results: list[SearchResult] = []
        queries = self._build_queries(request)

        for query in queries:
            encoded = quote_plus(query)
            for mp in self.MARKETPLACES:
                results.append(
                    SearchResult(
                        source=mp["source"],
                        category=SearchCategory.MARKETPLACE,
                        title=f"Søk på {mp['source']} ({mp['country']})",
                        description=f"Søk etter «{query}» på {mp['source']}",
                        url=mp["url_template"].format(query=encoded),
                        query_used=query,
                        confidence="medium",
                    )
                )

        return results

    def _build_queries(self, request: InvestigationRequest) -> list[str]:
        queries = profile_search_queries(request.full_name)
        for phone in request.all_phones():
            queries.append(phone)
        for email in request.all_emails():
            queries.append(email)
        return list(dict.fromkeys(queries))
