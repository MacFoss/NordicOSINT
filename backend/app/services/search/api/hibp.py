import httpx

from app.config import settings
from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.search.base import BaseSearchModule


class HIBPModule(BaseSearchModule):
    """Have I Been Pwned — sjekk om e-post har vært involvert i datalekkasjer."""

    name = "hibp"
    description = "Datalekkasje-sjekk via Have I Been Pwned API"

    API_URL = "https://haveibeenpwned.com/api/v3/breachedaccount/{email}"

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        emails = request.all_emails()
        if not emails:
            return []

        results: list[SearchResult] = []
        for email in emails:
            results.extend(await self._check_email(email))
        return results

    async def _check_email(self, email: str) -> list[SearchResult]:
        if not settings.hibp_api_key:
            return [
                SearchResult(
                    source="Have I Been Pwned",
                    category=SearchCategory.DATA_BREACH,
                    result_type=ResultType.LINK,
                    title="HIBP — API-nøkkel mangler",
                    description=(
                        "Legg til HIBP_API_KEY i .env for å aktivere datalekkasje-sjekk."
                    ),
                    url=f"https://haveibeenpwned.com/account/{email}",
                    query_used=email,
                    confidence="low",
                )
            ]

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                self.API_URL.format(email=email),
                headers={
                    "hibp-api-key": settings.hibp_api_key,
                    "user-agent": "NordicOSINT-BackgroundCheck/1.0",
                },
                params={"truncateResponse": "false"},
            )

            if response.status_code == 404:
                return [
                    SearchResult(
                        source="Have I Been Pwned",
                        category=SearchCategory.DATA_BREACH,
                        result_type=ResultType.METADATA,
                        title="Ingen kjente datalekkasjer",
                        description=f"E-postadressen {email} ble ikke funnet i noen kjente datalekkasjer.",
                        query_used=email,
                        data={"breach_count": 0, "breaches": []},
                        confidence="high",
                    )
                ]

            if response.status_code != 200:
                return [
                    SearchResult(
                        source="Have I Been Pwned",
                        category=SearchCategory.DATA_BREACH,
                        result_type=ResultType.ERROR,
                        title="HIBP-sjekk feilet",
                        description=f"API returnerte status {response.status_code}",
                        query_used=email,
                        confidence="low",
                    )
                ]

            breaches = response.json()
            breach_names = [b["Name"] for b in breaches]
            return [
                SearchResult(
                    source="Have I Been Pwned",
                    category=SearchCategory.DATA_BREACH,
                    result_type=ResultType.FINDING,
                    title=f"Funnet i {len(breaches)} datalekkasje(r)",
                    description=f"E-post funnet i: {', '.join(breach_names)}",
                    url=f"https://haveibeenpwned.com/account/{email}",
                    query_used=email,
                    snippet=", ".join(breach_names),
                    data={
                        "breach_count": len(breaches),
                        "breaches": [
                            {
                                "name": b["Name"],
                                "date": b.get("BreachDate"),
                                "data_classes": b.get("DataClasses", []),
                            }
                            for b in breaches
                        ],
                    },
                    confidence="high",
                )
            ]
