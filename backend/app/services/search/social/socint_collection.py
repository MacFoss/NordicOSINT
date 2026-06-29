"""
Kuraterte SOCINT-verktøy fra osintambition/Social-Media-OSINT-Tools-Collection.

Kun offentlige søkelenker egnet for samtykkebasert bakgrunnssjekk —
ingen invasive scrapere eller «stalking»-verktøy.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote, quote_plus

from app.models.investigation import InvestigationRequest, ResultType, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import profile_search_queries, username_candidates

QueryMode = Literal["profile", "username", "email", "static"]

COLLECTION_REF = "osintambition/Social-Media-OSINT-Tools-Collection"


@dataclass(frozen=True)
class SocintTool:
    source: str
    platform: str
    title: str
    description: str
    url_template: str
    query_mode: QueryMode = "profile"
    confidence: str = "medium"


# Kuratert fra https://github.com/osintambition/Social-Media-OSINT-Tools-Collection
SOCINT_TOOLS: list[SocintTool] = [
    # --- Tverrgående ---
    SocintTool(
        "Social Searcher",
        "Tverrgående",
        "Social Searcher — omtaler",
        "Overvåk offentlige omtaler på tvers av sosiale nettverk",
        "https://www.social-searcher.com/social-buzz/?q={query}",
    ),
    SocintTool(
        "Search is Back",
        "Facebook",
        "Search is Back — Facebook-personer",
        "Avansert personsøk på Facebook (sted, relasjoner m.m.)",
        "https://searchisback.com/",
        query_mode="static",
    ),
    # --- Facebook ---
    SocintTool(
        "SOWsearch",
        "Facebook",
        "SOWsearch — Facebook-søk",
        "Demonstrasjon av Facebooks søkefunksjon med filtre",
        "https://www.sowsearch.info/",
        query_mode="static",
    ),
    SocintTool(
        "Who Posted What",
        "Facebook",
        "Who Posted What — nøkkelord",
        "Søk offentlige Facebook-innlegg på nøkkelord og dato",
        "https://whopostedwhat.com/",
        query_mode="static",
    ),
    SocintTool(
        "IntelX Facebook",
        "Facebook",
        "IntelligenceX — Facebook",
        "Facebook personsøk via IntelligenceX",
        "https://intelx.io/tools?tab=facebook",
        query_mode="static",
    ),
    # --- Instagram ---
    SocintTool(
        "Picuki",
        "Instagram",
        "Picuki — Instagram-profil",
        "Se offentlig Instagram-innhold uten innlogging (brukernavn)",
        "https://www.picuki.com/profile/{username}",
        query_mode="username",
    ),
    SocintTool(
        "IMGinn",
        "Instagram",
        "IMGinn — Instagram-profil",
        "Offentlig Instagram-visning via brukernavn",
        "https://imginn.io/{username}",
        query_mode="username",
    ),
    SocintTool(
        "Inflact Analyzer",
        "Instagram",
        "Inflact — profilanalyse",
        "Statistikk for offentlig Instagram-profil",
        "https://inflact.com/tools/profile-analyzer/?input={username}",
        query_mode="username",
    ),
    # --- LinkedIn ---
    SocintTool(
        "RecruitEm",
        "LinkedIn",
        "RecruitEm — X-Ray LinkedIn",
        "Bygg Google boolean-søk for LinkedIn-profiler",
        "https://recruitin.net/",
        query_mode="static",
    ),
    SocintTool(
        "LinkedIn Boolean",
        "LinkedIn",
        "LinkedProspect — Boolean-søk",
        "Boolean personsøk på LinkedIn",
        "https://linkedprospect.com/linkedin-boolean-search-tool/#tool",
        query_mode="static",
    ),
    SocintTool(
        "ReverseContact",
        "LinkedIn",
        "ReverseContact — e-post → LinkedIn",
        "Finn LinkedIn-profiler knyttet til e-postadresse",
        "https://www.reversecontact.com/",
        query_mode="email",
        confidence="high",
    ),
    SocintTool(
        "IntelX LinkedIn",
        "LinkedIn",
        "IntelligenceX — LinkedIn",
        "LinkedIn personsøk via IntelligenceX",
        "https://intelx.io/tools?tab=linkedin",
        query_mode="static",
    ),
    SocintTool(
        "Google CSE LinkedIn",
        "LinkedIn",
        "Google — site:linkedin.com",
        "Programmerbart Google-søk mot LinkedIn-profiler",
        "https://cse.google.com/cse?cx=daaf18e804f81bed0&q={query}",
    ),
    # --- X / Twitter ---
    SocintTool(
        "FollowerWonk",
        "X (Twitter)",
        "FollowerWonk — bio-søk",
        "Finn Twitter-kontoer via bio-tekst",
        "https://followerwonk.com/bio?q={query}",
    ),
    SocintTool(
        "X Advanced Search",
        "X (Twitter)",
        "X — avansert søk",
        "Avansert personsøk og filtre på X",
        "https://x.com/search-advanced",
        query_mode="static",
    ),
    SocintTool(
        "memory.lol",
        "X (Twitter)",
        "memory.lol — brukerhistorikk",
        "Historisk informasjon om Twitter/X-brukere",
        "https://memory.lol/app/?q={username}",
        query_mode="username",
    ),
    SocintTool(
        "Aware Online Twitter",
        "X (Twitter)",
        "Aware Online — Twitter-verktøy",
        "Bygg avanserte Twitter-søkestrenger",
        "https://www.aware-online.com/en/osint-tools/twitter-search-tool/",
        query_mode="static",
    ),
    # --- Reddit ---
    SocintTool(
        "Reddit Comment Search",
        "Reddit",
        "Reddit Comment Search",
        "Søk i Reddit-kommentarer",
        "https://redditcommentsearch.com/?query={query}",
    ),
    SocintTool(
        "Redditery",
        "Reddit",
        "Redditery — utforsk",
        "Utforsk Reddit-poster og kommentarer",
        "http://www.redditery.com/search?q={query}",
    ),
    SocintTool(
        "OSINT Combine Reddit",
        "Reddit",
        "OSINT Combine — postanalyse",
        "Analyser Reddit-poster for OSINT",
        "https://www.osintcombine.com/reddit-post-analyser",
        query_mode="static",
    ),
    # --- TikTok ---
    SocintTool(
        "Mavekite",
        "TikTok",
        "Mavekite — TikTok-profil",
        "Søk TikTok-profil via brukernavn",
        "https://mavekite.com/@{username}",
        query_mode="username",
    ),
    SocintTool(
        "Exolyt",
        "TikTok",
        "Exolyt — TikTok-analyse",
        "Analyse av offentlig TikTok-profil",
        "https://exolyt.com/user/{username}",
        query_mode="username",
    ),
    # --- GitHub ---
    SocintTool(
        "GitHub Search",
        "GitHub",
        "GitHub — brukersøk",
        "Søk GitHub-brukere",
        "https://github.com/search?q={query}&type=users",
    ),
    # --- Telegram ---
    SocintTool(
        "Telegram",
        "Telegram",
        "Telegram — brukernavn",
        "Offentlig Telegram-profil via @brukernavn",
        "https://t.me/{username}",
        query_mode="username",
    ),
    # --- Pinterest ---
    SocintTool(
        "SourcingLab Pinterest",
        "Pinterest",
        "SourcingLab — Pinterest",
        "Søk pins, tavler og brukere på Pinterest",
        "https://sourcinglab.io/search/pinterest?q={query}",
    ),
]


class SocintCollectionModule(BaseSearchModule):
    """
    Manuelle SOCINT-lenker kuratert fra Social-Media-OSINT-Tools-Collection.
    """

    name = "socint_collection"
    description = (
        "Kuraterte sosiale medier-OSINT-verktøy "
        f"({COLLECTION_REF})"
    )

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        profile_q = profile_search_queries(request.full_name)
        username_q = username_candidates(
            request.full_name,
            request.primary_email(),
            request.primary_phone(),
            emails=request.all_emails(),
            phones=request.all_phones(),
        )
        emails = request.all_emails()

        results: list[SearchResult] = []
        by_platform: dict[str, int] = {}

        for tool in SOCINT_TOOLS:
            queries = self._queries_for_tool(tool, profile_q, username_q, emails)
            if not queries:
                if tool.query_mode != "static":
                    continue
                queries = [""]

            for query in queries:
                url = self._build_url(tool, query)
                by_platform[tool.platform] = by_platform.get(tool.platform, 0) + 1
                desc = tool.description
                if query:
                    desc = f"{tool.description} — «{query}»"

                results.append(
                    SearchResult(
                        source=tool.source,
                        category=SearchCategory.SOCIAL_MEDIA,
                        result_type=ResultType.LINK,
                        title=tool.title,
                        description=desc,
                        url=url,
                        query_used=query or None,
                        data={
                            "platform": tool.platform,
                            "collection": COLLECTION_REF,
                            "query_mode": tool.query_mode,
                        },
                        confidence=tool.confidence,
                    )
                )

        results.insert(
            0,
            SearchResult(
                source="SOCINT Collection",
                category=SearchCategory.SOCIAL_MEDIA,
                result_type=ResultType.METADATA,
                title=f"SOCINT-verktøy — {len(results)} lenker",
                description=(
                    f"{len(SOCINT_TOOLS)} kuraterte verktøy fra "
                    f"{COLLECTION_REF} (HR-egnet utvalg)."
                ),
                data={"platforms": by_platform, "tools_count": len(SOCINT_TOOLS)},
                confidence="medium",
            ),
        )

        return results

    def _queries_for_tool(
        self,
        tool: SocintTool,
        profile_q: list[str],
        username_q: list[str],
        emails: list[str],
    ) -> list[str]:
        if tool.query_mode == "static":
            return [""]
        if tool.query_mode == "email":
            return emails if emails else []
        if tool.query_mode == "username":
            return username_q[:4]
        return profile_q[:3]

    def _build_url(self, tool: SocintTool, query: str) -> str:
        if tool.query_mode == "username":
            encoded = quote(query, safe="")
        elif tool.query_mode == "profile":
            encoded = quote_plus(query)
        elif tool.query_mode == "email":
            encoded = quote_plus(query)
        else:
            return tool.url_template
        return tool.url_template.format(query=encoded, username=encoded, email=encoded)
