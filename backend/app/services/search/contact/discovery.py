"""Manuelle søk for å finne telefon, e-post og adresse knyttet til personen."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote_plus

from app.services.search.url_utils import encode_query_value

from app.models.investigation import InvestigationRequest, ResultType, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import profile_search_queries

QueryMode = Literal["profile", "email", "phone", "static", "cross"]


@dataclass(frozen=True)
class ContactTool:
    source: str
    group: str
    title: str
    description: str
    url_template: str
    query_mode: QueryMode = "profile"
    confidence: str = "medium"


CONTACT_TOOLS: list[ContactTool] = [
    ContactTool(
        "Google",
        "Telefon",
        "Google — navn + telefon",
        "Finn telefonnummer knyttet til navn i åpne kilder",
        'https://www.google.com/search?q="{name}"+telefon+OR+mobil',
    ),
    ContactTool(
        "1881.no",
        "Telefon",
        "1881 — personoppslag",
        "Norsk telefonkatalog — søk på fullt navn",
        "https://www.1881.no/?query={query}",
    ),
    ContactTool(
        "Gulesider",
        "Telefon",
        "Gulesider — personer",
        "Telefon og adresse i Gulesider",
        "https://www.gulesider.no/{query}/personer",
    ),
    ContactTool(
        "NumLookup",
        "Telefon",
        "NumLookup — revers telefon",
        "Slå opp ukjent nummer (hvis du finner ett)",
        "https://www.numlookup.com/",
        query_mode="static",
    ),
    ContactTool(
        "IntelX",
        "Telefon",
        "IntelligenceX — telefon",
        "Søk etter telefonnummer i lekkede datasett",
        "https://intelx.io/tools?tab=phone",
        query_mode="static",
    ),
    ContactTool(
        "Google",
        "E-post",
        "Google — navn + e-post",
        "Finn e-postadresser knyttet til personen",
        'https://www.google.com/search?q="{name}"+email+OR+e-post+OR+"@"',
    ),
    ContactTool(
        "ReverseContact",
        "E-post",
        "ReverseContact — e-post → profiler",
        "Knytt kjent e-post til sosiale profiler",
        "https://www.reversecontact.com/",
        query_mode="email",
        confidence="high",
    ),
    ContactTool(
        "Hunter.io",
        "E-post",
        "Hunter — e-post på domene",
        "Finn e-postmønstre hvis du kjenner arbeidsgiver/domene",
        "https://hunter.io/email-finder",
        query_mode="static",
    ),
    ContactTool(
        "Google",
        "E-post",
        "Google — e-post direkte",
        "Søk på oppgitt e-postadresse",
        "https://www.google.com/search?q={query}",
        query_mode="email",
    ),
    ContactTool(
        "Have I Been Pwned",
        "E-post",
        "HIBP — e-post i lekkasjer",
        "Sjekk om e-post finnes i datalekkasjer (manuelt)",
        "https://haveibeenpwned.com/account/{query}",
        query_mode="email",
    ),
    ContactTool(
        "Google",
        "Adresse",
        "Google — navn + adresse",
        "Finn bostedsadresse eller poststed i åpne kilder",
        'https://www.google.com/search?q="{name}"+adresse+OR+bosted+OR+postnummer',
    ),
    ContactTool(
        "1881.no",
        "Adresse",
        "1881 — adresseoppslag",
        "Adresse og telefon via navn",
        "https://www.1881.no/?query={query}",
    ),
    ContactTool(
        "Proff.no",
        "Adresse",
        "Proff — rollesøk",
        "Personroller og næringslivstilknytning",
        "https://www.proff.no/rollesøk?q={query}",
    ),
    ContactTool(
        "Brreg",
        "Adresse",
        "Enhetsregisteret",
        "Oppslag i Brønnøysundregistrene etter navn",
        "https://virksomhet.brreg.no/nb/oppslag/enheter?navn={query}",
    ),
    ContactTool(
        "Kartverket",
        "Adresse",
        "Kartverket — adressesøk",
        "Offentlig adresseregister (Norge)",
        "https://www.geonorge.no/aktuelt/om-geonorge/sok/",
        query_mode="static",
    ),
    ContactTool(
        "Eniro.se",
        "Adresse",
        "Eniro (Sverige)",
        "Adresse og telefon i Sverige",
        "https://www.eniro.se/{query}/personer",
    ),
    ContactTool(
        "Google",
        "Kryss-søk",
        "Google — navn + e-post + telefon",
        "Kombinert kontaktinfo-søk",
        'https://www.google.com/search?q="{name}"+{email}+{phone}',
        query_mode="cross",
    ),
    ContactTool(
        "Pipl (via Google)",
        "Kryss-søk",
        "Google site:pipl.com",
        "People search aggregator",
        'https://www.google.com/search?q=site:pipl.com+"{name}"',
    ),
]


class ContactDiscoveryModule(BaseSearchModule):
    """Spissede manuelle søk for telefon, e-post og adresse."""

    name = "contact_discovery"
    description = "Finn tilknyttede telefonnummer, e-postadresser og adresser"

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        name = request.full_name
        name_q = profile_search_queries(name)
        emails = request.all_emails()
        phones = request.all_phones()
        results: list[SearchResult] = []

        for tool in CONTACT_TOOLS:
            query_specs = self._query_specs(tool, name_q, emails, phones, name)
            if not query_specs and tool.query_mode != "static":
                continue
            if not query_specs:
                query_specs = [{"query": name, "email": "", "phone": ""}]

            for spec in query_specs:
                query = spec["query"]
                url = self._url(
                    tool,
                    query,
                    name,
                    spec.get("email", ""),
                    spec.get("phone", ""),
                )
                label = query or name
                results.append(
                    SearchResult(
                        source=tool.source,
                        category=SearchCategory.CONTACT_DISCOVERY,
                        result_type=ResultType.LINK,
                        title=tool.title,
                        description=f"{tool.description} ({tool.group}) — «{label}»",
                        url=url,
                        query_used=label,
                        data={
                            "group": tool.group,
                            "tool": tool.title,
                            "email": spec.get("email") or None,
                            "phone": spec.get("phone") or None,
                        },
                        confidence=tool.confidence,
                    )
                )

        for email in emails:
            results.append(
                SearchResult(
                    source="Google",
                    category=SearchCategory.CONTACT_DISCOVERY,
                    result_type=ResultType.LINK,
                    title="Google — flere e-poster",
                    description=f"Kombinert navn + e-post: {email}",
                    url=(
                        "https://www.google.com/search?q="
                        f"@{encode_query_value(name)}@"
                        f"+@{encode_query_value(email)}@"
                    ),
                    query_used=email,
                    data={"group": "E-post", "tool": "Ekstra e-post", "email": email},
                    confidence="medium",
                )
            )

        for phone in phones:
            results.append(
                SearchResult(
                    source="Google",
                    category=SearchCategory.CONTACT_DISCOVERY,
                    result_type=ResultType.LINK,
                    title="Google — flere telefonnummer",
                    description=f"Kombinert navn + telefon: {phone}",
                    url=(
                        "https://www.google.com/search?q="
                        f"@{encode_query_value(name)}@"
                        f"+{encode_query_value(phone)}"
                    ),
                    query_used=phone,
                    data={"group": "Telefon", "tool": "Ekstra telefon", "phone": phone},
                    confidence="medium",
                )
            )

        by_group: dict[str, int] = {}
        for r in results:
            g = (r.data or {}).get("group", "?")
            by_group[g] = by_group.get(g, 0) + 1

        link_count = len(results)
        results.insert(
            0,
            SearchResult(
                source="Kontaktinfo",
                category=SearchCategory.CONTACT_DISCOVERY,
                result_type=ResultType.METADATA,
                title=f"Kontaktoppslag — {link_count} søkelenker",
                description=(
                    "Manuelle søk for å finne telefon, e-post og adresse knyttet til personen. "
                    f"E-poster: {len(emails) or 'ingen oppgitt'} · "
                    f"Telefon: {len(phones) or 'ingen oppgitt'}"
                ),
                data={"groups": by_group, "emails": emails, "phones": phones},
                confidence="medium",
            ),
        )
        return results

    def _query_specs(
        self,
        tool: ContactTool,
        name_q: list[str],
        emails: list[str],
        phones: list[str],
        name: str,
    ) -> list[dict[str, str]]:
        if tool.query_mode == "static":
            return [{"query": name, "email": emails[0] if emails else "", "phone": phones[0] if phones else ""}]
        if tool.query_mode == "cross":
            if not emails and not phones:
                return [{"query": name, "email": "", "phone": ""}]
            specs: list[dict[str, str]] = []
            email_vals = emails or [""]
            phone_vals = phones or [""]
            for email in email_vals[:3]:
                for phone in phone_vals[:3]:
                    specs.append({"query": name, "email": email, "phone": phone})
            return specs[:6]
        if tool.query_mode == "email":
            if emails:
                return [{"query": e, "email": e, "phone": ""} for e in emails]
            return [{"query": q, "email": "", "phone": ""} for q in name_q[:2]]
        if tool.query_mode == "phone":
            if phones:
                return [{"query": p, "email": "", "phone": p} for p in phones]
            return [{"query": q, "email": "", "phone": ""} for q in name_q[:2]]
        return [{"query": q, "email": "", "phone": ""} for q in name_q[:3]]

    def _url(
        self,
        tool: ContactTool,
        query: str,
        name: str,
        email: str,
        phone: str,
    ) -> str:
        if tool.query_mode in ("static", "cross"):
            if any(p in tool.url_template for p in ("{name}", "{email}", "{phone}", "{query}")):
                return tool.url_template.format(
                    name=quote_plus(name),
                    email=quote_plus(email),
                    phone=quote_plus(phone),
                    query=quote_plus(query or name),
                )
            return tool.url_template
        slug = query.replace(" ", "+")
        encoded = quote_plus(query)
        return tool.url_template.format(
            query=encoded if "?" in tool.url_template else slug,
            name=quote_plus(name),
            email=quote_plus(email),
            phone=quote_plus(phone),
        )
