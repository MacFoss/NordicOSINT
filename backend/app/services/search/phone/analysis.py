import phonenumbers
from phonenumbers import carrier, geocoder, timezone

from app.models.investigation import InvestigationRequest, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule


class PhoneAnalysisModule(BaseSearchModule):
    """Analyserer og validerer nordiske telefonnumre."""

    name = "phone_analysis"
    description = "Telefonnummer-validering og oppslag"

    LOOKUP_SERVICES = [
        ("1881.no", "https://www.1881.no/?query={phone}"),
        ("Gulesider", "https://www.gulesider.no/{phone}/personer"),
        ("Eniro.se", "https://www.eniro.se/{phone}/personer"),
        ("Krak.dk", "https://www.krak.dk/{phone}/personer"),
        ("Truecaller (web)", "https://www.google.com/search?q=site:truecaller.com+{phone}"),
        ("Nummeropplysningen", "https://www.nummeropplysningen.no/?search={phone}"),
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        phones = request.all_phones()
        if not phones:
            return []

        results: list[SearchResult] = []
        for phone in phones:
            results.extend(self._results_for_phone(phone.strip()))
        return results

    def _results_for_phone(self, phone: str) -> list[SearchResult]:
        results: list[SearchResult] = []
        metadata = self._analyze_phone(phone)

        results.append(
            SearchResult(
                source="Telefonanalyse",
                category=SearchCategory.PHONE,
                title="Telefonnummer-analyse",
                description=metadata["description"],
                query_used=phone,
                data=metadata,
                confidence="high" if metadata["valid"] else "low",
            )
        )

        normalized = metadata.get("e164", phone).replace("+", "")
        for source, url_template in self.LOOKUP_SERVICES:
            results.append(
                SearchResult(
                    source=source,
                    category=SearchCategory.PHONE,
                    title=f"Oppslag: {source}",
                    description=f"Søk etter telefonnummer {phone}",
                    url=url_template.format(phone=normalized),
                    query_used=phone,
                    confidence="medium",
                )
            )

        return results

    def _analyze_phone(self, phone: str) -> dict:
        nordic_regions = ("NO", "SE", "DK", "FI", "IS")
        for region in nordic_regions:
            try:
                parsed = phonenumbers.parse(phone, region)
                if phonenumbers.is_valid_number(parsed):
                    return {
                        "valid": True,
                        "e164": phonenumbers.format_number(
                            parsed, phonenumbers.PhoneNumberFormat.E164
                        ),
                        "national": phonenumbers.format_number(
                            parsed, phonenumbers.PhoneNumberFormat.NATIONAL
                        ),
                        "international": phonenumbers.format_number(
                            parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL
                        ),
                        "country": geocoder.description_for_number(parsed, "no"),
                        "region_code": region,
                        "carrier": carrier.name_for_number(parsed, "no") or "Ukjent",
                        "timezones": list(timezone.time_zones_for_number(parsed)),
                        "description": (
                            f"Gyldig {region}-nummer: "
                            f"{phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)}"
                        ),
                    }
            except phonenumbers.NumberParseException:
                continue

        return {
            "valid": False,
            "description": f"Kunne ikke validere telefonnummer: {phone}",
        }
