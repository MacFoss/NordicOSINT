from dataclasses import dataclass
from typing import Literal

SiteGroup = Literal["social", "nordic", "adult"]


@dataclass(frozen=True)
class UsernameSite:
    id: str
    name: str
    domain: str
    group: SiteGroup
    url: str
    not_found_status: tuple[int, ...] = (404,)
    not_found_text: tuple[str, ...] = ()


# Sherlock-stil: HTTP GET på profil-URL. 200 uten «not found»-tekst = treff.
USERNAME_SITES: list[UsernameSite] = [
    # --- Sosiale medier ---
    UsernameSite("github", "GitHub", "github.com", "social", "https://github.com/{}"),
    UsernameSite("gitlab", "GitLab", "gitlab.com", "social", "https://gitlab.com/{}"),
    UsernameSite("reddit", "Reddit", "reddit.com", "social", "https://www.reddit.com/user/{}"),
    UsernameSite("twitter", "X", "x.com", "social", "https://x.com/{}", not_found_text=("this account doesn't exist",)),
    UsernameSite("instagram", "Instagram", "instagram.com", "social", "https://www.instagram.com/{}/", not_found_text=("sorry, this page isn't available",)),
    UsernameSite("tiktok", "TikTok", "tiktok.com", "social", "https://www.tiktok.com/@{}", not_found_text=("couldn't find this account",)),
    UsernameSite("pinterest", "Pinterest", "pinterest.com", "social", "https://www.pinterest.com/{}/"),
    UsernameSite("tumblr", "Tumblr", "tumblr.com", "social", "https://{}.tumblr.com"),
    UsernameSite("medium", "Medium", "medium.com", "social", "https://medium.com/@{}"),
    UsernameSite("deviantart", "DeviantArt", "deviantart.com", "social", "https://www.deviantart.com/{}"),
    UsernameSite("flickr", "Flickr", "flickr.com", "social", "https://www.flickr.com/people/{}/"),
    UsernameSite("soundcloud", "SoundCloud", "soundcloud.com", "social", "https://soundcloud.com/{}"),
    UsernameSite("spotify_user", "Spotify (bruker)", "open.spotify.com", "social", "https://open.spotify.com/user/{}"),
    UsernameSite("youtube", "YouTube", "youtube.com", "social", "https://www.youtube.com/@{}"),
    UsernameSite("twitch", "Twitch", "twitch.tv", "social", "https://www.twitch.tv/{}"),
    UsernameSite("steam", "Steam", "steamcommunity.com", "social", "https://steamcommunity.com/id/{}"),
    # --- Nordiske tjenester ---
    UsernameSite("finn", "Finn.no (bruker)", "finn.no", "nordic", "https://www.finn.no/pw/user/{}/profile"),
    UsernameSite("tise", "Tise", "tise.com", "nordic", "https://tise.com/{}", not_found_text=("page not found",)),
    UsernameSite("blocket", "Blocket", "blocket.se", "nordic", "https://www.blocket.se/profile/{}"),
    # --- Vokseninnhold (kun offentlige profiler) ---
    UsernameSite("pornhub", "Pornhub", "pornhub.com", "adult", "https://www.pornhub.com/users/{}", not_found_text=("not found",)),
    UsernameSite("xvideos", "XVideos", "xvideos.com", "adult", "https://www.xvideos.com/profiles/{}", not_found_text=("unknown profile",)),
    UsernameSite("xhamster", "xHamster", "xhamster.com", "adult", "https://xhamster.com/users/{}", not_found_text=("page not found",)),
    UsernameSite("redtube", "RedTube", "redtube.com", "adult", "https://www.redtube.com/users/{}", not_found_text=("not found",)),
    UsernameSite("chaturbate", "Chaturbate", "chaturbate.com", "adult", "https://chaturbate.com/{}", not_found_text=("not found", "page cannot be found")),
]
