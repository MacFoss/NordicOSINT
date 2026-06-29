from urllib.parse import quote_plus

from app.models.investigation import InvestigationRequest, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule


class WebSearchModule(BaseSearchModule):
    """Generelle nettsøk og Google dorks for dypere OSINT."""

    name = "web_search"
    description = "Google, Bing og spesialiserte søkestrenger"

    DORK_TEMPLATES = [
        ("Google — fullt navn", "https://www.google.com/search?q={query}"),
        ("Google — navn + e-post", 'https://www.google.com/search?q="{name}"+{email}'),
        ("Google — navn + telefon", 'https://www.google.com/search?q="{name}"+{phone}'),
        ("Google — PDF-dokumenter", 'https://www.google.com/search?q="{name}"+filetype:pdf'),
        ("Google — LinkedIn-profil", 'https://www.google.com/search?q=site:linkedin.com+"{name}"'),
        ("Google — Finn-annonser", 'https://www.google.com/search?q=site:finn.no+"{name}"'),
        ("Google — Blocket", 'https://www.google.com/search?q=site:blocket.se+"{name}"'),
        ("Bing", "https://www.bing.com/search?q={query}"),
        ("DuckDuckGo", "https://duckduckgo.com/?q={query}"),
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        results: list[SearchResult] = []
        name = request.full_name
        emails = request.all_emails()
        phones = request.all_phones()
        primary_email = emails[0] if emails else ""
        primary_phone = phones[0] if phones else ""

        for title, template in self.DORK_TEMPLATES:
            specs: list[tuple[str, str, str]] = []
            if "{email}" in template:
                specs = [(e, e, primary_phone) for e in emails] if emails else []
            elif "{phone}" in template:
                specs = [(primary_email, p, p) for p in phones] if phones else []
            else:
                specs = [(primary_email, primary_phone, primary_phone)]

            if not specs:
                continue

            for email_val, phone_val, phone_for_url in specs:
                query = template.format(
                    query=quote_plus(name),
                    name=quote_plus(name),
                    email=quote_plus(email_val),
                    phone=quote_plus(phone_for_url),
                )
                results.append(
                    SearchResult(
                        source=title.split(" — ")[0],
                        category=SearchCategory.WEB_SEARCH,
                        title=title,
                        description=f"Nettsøk relatert til {name}",
                        url=query if query.startswith("http") else f"https://www.google.com/search?q={query}",
                        query_used=name,
                        confidence="medium",
                    )
                )

        return results
