from urllib.parse import quote_plus

from app.models.investigation import InvestigationRequest, ResultType, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import profile_search_queries


class SocialMediaSearch(BaseSearchModule):
    """Søk på sosiale medier — offentlige profiler og innhold."""

    name = "social_media"
    description = "Facebook, LinkedIn, Instagram, X/Twitter, TikTok m.fl."

    PLATFORMS = [
        {
            "source": "Facebook",
            "url_template": "https://www.facebook.com/search/people/?q={query}",
            "alt_url": "https://www.facebook.com/search/posts/?q={query}",
        },
        {
            "source": "LinkedIn",
            "url_template": "https://www.linkedin.com/search/results/people/?keywords={query}",
        },
        {
            "source": "Instagram",
            "url_template": "https://www.google.com/search?q=site:instagram.com+{query}",
        },
        {
            "source": "X (Twitter)",
            "url_template": "https://x.com/search?q={query}&f=user",
        },
        {
            "source": "TikTok",
            "url_template": "https://www.tiktok.com/search/user?q={query}",
        },
        {
            "source": "Snapchat",
            "url_template": "https://www.google.com/search?q=site:snapchat.com+{query}",
        },
        {
            "source": "YouTube",
            "url_template": "https://www.youtube.com/results?search_query={query}",
        },
        {
            "source": "Pinterest",
            "url_template": "https://www.pinterest.com/search/pins/?q={query}",
        },
        {
            "source": "Reddit",
            "url_template": "https://www.reddit.com/search/?q={query}&type=user",
        },
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        results: list[SearchResult] = []
        queries = self._build_queries(request)

        for query in queries:
            encoded = quote_plus(query)
            for platform in self.PLATFORMS:
                results.append(
                    SearchResult(
                        source=platform["source"],
                        category=SearchCategory.SOCIAL_MEDIA,
                        result_type=ResultType.LINK,
                        title=f"Søk på {platform['source']}",
                        description=f"Finn offentlige profiler/innhold for «{query}»",
                        url=platform["url_template"].format(query=encoded),
                        query_used=query,
                        confidence="medium",
                    )
                )
                if "alt_url" in platform:
                    results.append(
                        SearchResult(
                            source=f"{platform['source']} (innlegg)",
                            category=SearchCategory.SOCIAL_MEDIA,
                            result_type=ResultType.LINK,
                            title=f"Innlegg på {platform['source']}",
                            description=f"Søk i offentlige innlegg for «{query}»",
                            url=platform["alt_url"].format(query=encoded),
                            query_used=query,
                            confidence="low",
                        )
                    )

        return results

    def _build_queries(self, request: InvestigationRequest) -> list[str]:
        return profile_search_queries(request.full_name)
