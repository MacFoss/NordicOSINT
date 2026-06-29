from app.services.search.url_utils import phrase_delimit


def name_parts(full_name: str) -> tuple[str, str]:
    parts = full_name.strip().split()
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[-1]


def profile_search_queries(full_name: str) -> list[str]:
    """
    Returnerer søkebegrep for profilsøk — alltid kombinasjoner av for- og etternavn.
    Enkeltstående fornavn eller etternavn utelates.
    """
    first, last = name_parts(full_name)
    queries: list[str] = []

    if first and last:
        queries.extend([
            f"{first} {last}",
            phrase_delimit(f"{first} {last}"),
            f"{first}{last}",
            f"{first}.{last}",
            f"{first}_{last}",
            f"{first}-{last}",
        ])
    elif first:
        # Kun ett navn oppgitt — bruk det, men ikke splitt
        queries.append(first)

    seen: set[str] = set()
    out: list[str] = []
    for q in queries:
        key = q.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(q.strip())
    return out


def username_candidates(
    full_name: str,
    email: str | None = None,
    phone: str | None = None,
    emails: list[str] | None = None,
    phones: list[str] | None = None,
) -> list[str]:
    """Brukernavn-varianter basert på fullt navn (+ e-post/telefon som ID)."""
    import re

    first, last = name_parts(full_name)
    candidates: list[str] = []

    if first and last:
        candidates.extend([
            f"{first}{last}",
            f"{first}.{last}",
            f"{first}_{last}",
            f"{first}-{last}",
            f"{first[0]}{last}",
            f"{first}{last[0]}",
        ])

    all_emails = list(emails or [])
    if email:
        all_emails = [email] + [e for e in all_emails if e.lower() != str(email).lower()]

    for addr in all_emails:
        local = str(addr).split("@")[0]
        candidates.append(local)
        candidates.append(local.replace(".", ""))

    all_phones = list(phones or [])
    if phone:
        all_phones = [phone] + [p for p in all_phones if p != phone]

    for num in all_phones:
        digits = re.sub(r"\D", "", num)
        if digits:
            candidates.append(digits)
            if digits.startswith("47") and len(digits) > 8:
                candidates.append(digits[2:])

    seen: set[str] = set()
    cleaned: list[str] = []
    for c in candidates:
        c = c.lower().strip()
        if len(c) >= 3 and c not in seen and re.match(r"^[a-z0-9._-]+$", c):
            seen.add(c)
            cleaned.append(c)
    return cleaned[:12]
