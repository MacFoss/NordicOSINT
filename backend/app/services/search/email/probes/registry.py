from dataclasses import dataclass
from typing import Awaitable, Callable

import httpx

from . import services, social
from .base import ProbeResult


@dataclass(frozen=True)
class ProbeDefinition:
    id: str
    name: str
    domain: str
    category: str
    description: str
    checker: Callable[[str, httpx.AsyncClient], Awaitable[ProbeResult]]


ALL_PROBES: list[ProbeDefinition] = [
    # Sosiale medier — høy verdi for bakgrunnssjekk
    ProbeDefinition(
        "twitter",
        "X (Twitter)",
        "x.com",
        "social_media",
        "Sjekker om e-post er registrert via X sitt registrerings-API",
        social.check_twitter,
    ),
    ProbeDefinition(
        "instagram",
        "Instagram",
        "instagram.com",
        "social_media",
        "Sjekker registrerings-endepunkt for e-post",
        social.check_instagram,
    ),
    ProbeDefinition(
        "facebook",
        "Facebook",
        "facebook.com",
        "social_media",
        "Sjekker registrerings-endepunkt for e-post",
        social.check_facebook,
    ),
    ProbeDefinition(
        "linkedin_hint",
        "LinkedIn",
        "linkedin.com",
        "social_media",
        "Sjekker om e-post er knyttet til LinkedIn-konto",
        services.check_linkedin,
    ),
    ProbeDefinition(
        "pinterest",
        "Pinterest",
        "pinterest.com",
        "social_media",
        "Sjekker om e-post allerede er i bruk",
        social.check_pinterest,
    ),
    ProbeDefinition(
        "reddit",
        "Reddit",
        "reddit.com",
        "social_media",
        "Sjekker e-post via Reddits validerings-API",
        social.check_reddit,
    ),
    ProbeDefinition(
        "discord",
        "Discord",
        "discord.com",
        "social_media",
        "Sjekker registrerings-endepunkt for e-post",
        social.check_discord,
    ),
    ProbeDefinition(
        "snapchat",
        "Snapchat",
        "snapchat.com",
        "social_media",
        "Sjekker registrerings-endepunkt for e-post",
        social.check_snapchat,
    ),
    ProbeDefinition(
        "tumblr",
        "Tumblr",
        "tumblr.com",
        "social_media",
        "Sjekker registrerings-validering for e-post",
        services.check_tumblr,
    ),
    # Musikk og media — populært i Norden
    ProbeDefinition(
        "spotify",
        "Spotify",
        "spotify.com",
        "social_media",
        "Sjekker om e-post er registrert på Spotify",
        social.check_spotify,
    ),
    ProbeDefinition(
        "lastfm",
        "Last.fm",
        "last.fm",
        "social_media",
        "Sjekker om e-post er i bruk på Last.fm",
        services.check_lastfm,
    ),
    ProbeDefinition(
        "flickr",
        "Flickr",
        "flickr.com",
        "social_media",
        "Sjekker om e-post er registrert på Flickr",
        services.check_flickr,
    ),
    # Produktivitet og kontoer
    ProbeDefinition(
        "microsoft",
        "Microsoft",
        "live.com",
        "email",
        "Sjekker om e-post har Microsoft-/Outlook-konto",
        services.check_microsoft,
    ),
    ProbeDefinition(
        "github",
        "GitHub",
        "github.com",
        "email",
        "Sjekker om e-post er registrert på GitHub",
        services.check_github,
    ),
    ProbeDefinition(
        "adobe",
        "Adobe",
        "adobe.com",
        "email",
        "Sjekker om e-post har Adobe-konto",
        services.check_adobe,
    ),
    ProbeDefinition(
        "dropbox",
        "Dropbox",
        "dropbox.com",
        "email",
        "Sjekker om e-post har Dropbox-konto",
        services.check_dropbox,
    ),
    ProbeDefinition(
        "firefox",
        "Firefox Account",
        "mozilla.org",
        "email",
        "Sjekker om e-post har Mozilla/Firefox-konto",
        services.check_firefox,
    ),
    ProbeDefinition(
        "wordpress",
        "WordPress.com",
        "wordpress.com",
        "email",
        "Sjekker om e-post er registrert på WordPress.com",
        services.check_wordpress,
    ),
    ProbeDefinition(
        "gravatar",
        "Gravatar",
        "gravatar.com",
        "email",
        "Sjekker om e-post har offentlig Gravatar-profil",
        services.check_gravatar,
    ),
    # Handel
    ProbeDefinition(
        "amazon",
        "Amazon",
        "amazon.com",
        "marketplace",
        "Sjekker om e-post har Amazon-konto",
        services.check_amazon,
    ),
]
