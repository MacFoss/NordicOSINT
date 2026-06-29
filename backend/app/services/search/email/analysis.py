from urllib.parse import quote_plus

from app.models.investigation import InvestigationRequest, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule


class EmailAnalysisModule(BaseSearchModule):
    """E-postanalyse og oppslag."""

    name = "email_analysis"
    description = "E-postvalidering og oppslag på tvers av tjenester"

    LOOKUP_SERVICES = [
        ("Hunter.io (web)", "https://hunter.io/email-verifier/{email}"),
        ("EmailRep", "https://emailrep.io/{email}"),
        ("Gravatar", "https://www.gravatar.com/{hash}"),
        ("Google", "https://www.google.com/search?q={email}"),
        ("Facebook", 'https://www.google.com/search?q=site:facebook.com+"{email}"'),
        ("LinkedIn", 'https://www.google.com/search?q=site:linkedin.com+"{email}"'),
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        emails = request.all_emails()
        if not emails:
            return []

        results: list[SearchResult] = []
        for email in emails:
            results.extend(self._results_for_email(email))
        return results

    def _results_for_email(self, email: str) -> list[SearchResult]:
        local, domain = email.split("@", 1)
        results: list[SearchResult] = []

        results.append(
            SearchResult(
                source="E-postanalyse",
                category=SearchCategory.EMAIL,
                title="E-postinformasjon",
                description=f"Lokal del: {local}, domene: {domain}",
                query_used=email,
                data={
                    "email": email,
                    "local_part": local,
                    "domain": domain,
                    "is_nordic_domain": domain.endswith(
                        (".no", ".se", ".dk", ".fi", ".is")
                    ),
                },
                confidence="high",
            )
        )

        for source, url_template in self.LOOKUP_SERVICES:
            if source == "Gravatar":
                continue
            url = url_template.format(email=quote_plus(email))
            results.append(
                SearchResult(
                    source=source,
                    category=SearchCategory.EMAIL,
                    title=f"E-postoppslag: {source}",
                    description=f"Søk etter {email}",
                    url=url,
                    query_used=email,
                    confidence="medium",
                )
            )

        return results
