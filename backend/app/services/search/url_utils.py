"""URL-hjelpere for søkelenker — @ som fraseavgrenser i stedet for anførselstegn (%22)."""

from urllib.parse import quote_plus


def phrase_delimit(term: str) -> str:
    """Eksakt/frasesøk: @term@ i URL i stedet for \"term\" som blir %22."""
    return f"@{term}@"


def encode_query_value(value: str) -> str:
    """Encoder søkeverdi; mellomrom som +."""
    return quote_plus(value, safe="")


def phrase_search_url(base: str, term: str, param: str = "q") -> str:
    """Bygger ?q=@term@ med encodet innhold, men uencodet @."""
    inner = encode_query_value(term)
    separator = "&" if "?" in base else "?"
    return f"{base}{separator}{param}=@{inner}@"


def phrase_query(term: str) -> str:
    """Søkestreng med @-fraseavgrensere (f.eks. Google/Bing-dorks)."""
    return phrase_delimit(term)
