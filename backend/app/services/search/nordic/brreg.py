from urllib.parse import quote_plus
from typing import Optional

import httpx

from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule

BRREG_BASE = "https://data.brreg.no/enhetsregisteret/api"


class BrregModule(BaseSearchModule):
    """Automatisk oppslag i Brønnøysundregistrene (åpent API)."""

    name = "brreg"
    description = "Søk i Enhetsregisteret etter navn og roller"

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        name = request.full_name
        encoded = quote_plus(name)
        results.append(
            SearchResult(
                source="Enhetsregisteret",
                category=SearchCategory.REGISTRY,
                result_type=ResultType.LINK,
                title="Søk i Enhetsregisteret",
                description=f"Manuelt oppslag etter «{name}» i Brønnøysundregistrene",
                url=f"https://virksomhet.brreg.no/nb/oppslag/enheter?navn={encoded}",
                query_used=name,
                confidence="high",
            )
        )

        async with httpx.AsyncClient(timeout=15.0) as client:
            # ENK / foretak med personnavn
            r = await client.get(
                f"{BRREG_BASE}/enheter",
                params={
                    "navn": name,
                    "navnMetodeForSoek": "FORTLOEPENDE",
                    "size": 10,
                },
                headers={"Accept": "application/json"},
            )
            if logger:
                logger.log_probe(
                    self.name, "enheter",
                    status="ok" if r.status_code == 200 else "error",
                    http_status=r.status_code,
                    response_preview=r.text[:300],
                )

            if r.status_code == 200:
                data = r.json()
                for enhet in data.get("_embedded", {}).get("enheter", []):
                    orgnr = enhet.get("organisasjonsnummer")
                    org_name = enhet.get("navn", "")
                    org_form = enhet.get("organisasjonsform", {}).get("beskrivelse", "")

                    role_hits = await self._check_roles(client, orgnr, name, logger)
                    desc = f"{org_name} ({org_form}) — org.nr {orgnr}"
                    if role_hits:
                        desc += f". Roller: {', '.join(role_hits)}"

                    results.append(
                        SearchResult(
                            source="Brønnøysundregistrene",
                            category=SearchCategory.REGISTRY,
                            result_type=ResultType.FINDING,
                            title=f"Enhet: {org_name}",
                            description=desc,
                            url=f"https://www.brreg.no/bedrift/oversikt/{orgnr}",
                            query_used=name,
                            data={
                                "organisasjonsnummer": orgnr,
                                "navn": org_name,
                                "organisasjonsform": org_form,
                                "roller": role_hits,
                                "forretningsadresse": enhet.get("forretningsadresse"),
                            },
                            confidence="high",
                        )
                    )

        if len(results) == 1:
            results.append(
                SearchResult(
                    source="Brønnøysundregistrene",
                    category=SearchCategory.REGISTRY,
                    result_type=ResultType.METADATA,
                    title="Ingen automatiske treff i Enhetsregisteret",
                    description=f"Bruk enhetsoppslag-lenken for manuell gjennomgang av «{name}»",
                    url=f"https://virksomhet.brreg.no/nb/oppslag/enheter?navn={encoded}",
                    query_used=name,
                    confidence="medium",
                )
            )

        return results

    async def _check_roles(
        self,
        client: httpx.AsyncClient,
        orgnr: str,
        person_name: str,
        logger: Optional[InvestigationLogger],
    ) -> list[str]:
        r = await client.get(
            f"{BRREG_BASE}/enheter/{orgnr}/roller",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return []

        hits: list[str] = []
        name_lower = person_name.lower()
        data = r.json()
        for group in data.get("rollegrupper", []):
            for rolle in group.get("roller", []):
                person = rolle.get("person", {})
                if not person:
                    continue
                pn = person.get("navn", {})
                full = " ".join(
                    filter(None, [pn.get("fornavn"), pn.get("mellomnavn"), pn.get("etternavn")])
                ).lower()
                if name_lower in full or full in name_lower:
                    type_desc = rolle.get("type", {}).get("beskrivelse", "Rolle")
                    hits.append(type_desc)

        if logger and hits:
            logger.log_probe(
                self.name, f"roller/{orgnr}",
                status="found",
                extra={"roles": hits},
            )
        return hits
