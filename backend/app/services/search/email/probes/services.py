import hashlib
import json

import httpx

from .base import ProbeResult, chrome_headers, error, found, not_found, rate_limited


async def check_github(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "GitHub", "github.com", "register"
    try:
        r = await client.post(
            "https://github.com/signup_check/email",
            json={"value": email},
            headers=chrome_headers(
                Origin="https://github.com",
                Referer="https://github.com/signup",
                **{"Content-Type": "application/json"},
            ),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        message = (data.get("message") or "").lower()
        if not data.get("success") and "already" in message:
            return found(service, domain, method, profile_url="https://github.com")
        if data.get("success"):
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_adobe(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Adobe", "adobe.com", "login"
    try:
        r = await client.post(
            "https://auth.services.adobe.com/signin/v2/users/accounts",
            headers=chrome_headers(
                Origin="https://auth.services.adobe.com",
                **{"Content-Type": "application/json"},
            ),
            json={"username": email, "usernameType": "EMAIL"},
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if isinstance(data, list) and len(data) > 0:
            account = data[0]
            return found(
                service,
                domain,
                method,
                profile_url="https://account.adobe.com",
                recovery_hint=account.get("authenticationMethods", [{}])[0].get("email")
                if account.get("authenticationMethods")
                else None,
            )
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_dropbox(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Dropbox", "dropbox.com", "login"
    try:
        r = await client.post(
            "https://www.dropbox.com/2/account/check_user_with_email_exists",
            headers=chrome_headers(
                Origin="https://www.dropbox.com",
                **{"Content-Type": "application/json"},
            ),
            json={"email": email},
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("exists") is True:
            return found(service, domain, method, profile_url="https://www.dropbox.com")
        if data.get("exists") is False:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_microsoft(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Microsoft", "live.com", "login"
    try:
        r = await client.get(
            "https://login.live.com/GetCredentialType.srf",
            params={"username": email, "mkt": "nb-NO"},
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("IfExistsResult") == 0:
            hints = data.get("Credentials", {}).get("PrefCredential") or None
            return found(
                service,
                domain,
                method,
                profile_url="https://account.microsoft.com",
                extra={"credential_hint": hints},
            )
        if data.get("IfExistsResult") == 1:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_gravatar(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Gravatar", "gravatar.com", "profile"
    email_hash = hashlib.md5(email.strip().lower().encode()).hexdigest()
    try:
        r = await client.get(
            f"https://www.gravatar.com/avatar/{email_hash}?d=404",
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 200:
            profile = await client.get(
                f"https://www.gravatar.com/{email_hash}.json",
                headers=chrome_headers(),
                timeout=12,
            )
            display_name = None
            if profile.status_code == 200:
                entries = profile.json().get("entry", [])
                if entries:
                    display_name = entries[0].get("displayName")
            return found(
                service,
                domain,
                method,
                profile_url=f"https://gravatar.com/{email_hash}",
                extra={"display_name": display_name} if display_name else {},
            )
        if r.status_code == 404:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_linkedin(email: str, client: httpx.AsyncClient) -> ProbeResult:
    """Sjekker via innloggingsskjema — krever CSRF-token fra login-siden."""
    import re

    service, domain, method = "LinkedIn", "linkedin.com", "login"
    try:
        login_page = await client.get(
            "https://www.linkedin.com/login",
            headers=chrome_headers(),
            timeout=12,
        )
        if login_page.status_code != 200:
            return rate_limited(service, domain, method)

        html = login_page.text
        csrf_match = re.search(r'name="loginCsrfParam"\s+value="([^"]+)"', html)
        token_match = re.search(r'name="csrfToken"\s+value="([^"]+)"', html)
        sid_match = re.search(r'name="sIdString"\s+value="([^"]*)"', html)

        if not csrf_match:
            return rate_limited(service, domain, method, extra={"reason": "no_csrf"})

        data = {
            "session_key": email,
            "session_password": "WrongPassword_CheckOnly!123",
            "loginCsrfParam": csrf_match.group(1),
        }
        if token_match:
            data["csrfToken"] = token_match.group(1)
        if sid_match:
            data["sIdString"] = sid_match.group(1)

        r = await client.post(
            "https://www.linkedin.com/uas/login-submit",
            data=data,
            headers=chrome_headers(
                Origin="https://www.linkedin.com",
                Referer="https://www.linkedin.com/login",
                **{"Content-Type": "application/x-www-form-urlencoded"},
            ),
            timeout=12,
            follow_redirects=True,
        )

        text = r.text.lower()
        url = str(r.url).lower()

        if any(
            m in text
            for m in (
                "password",
                "welcome back",
                "checkpoint",
                "utfordring",
                "passord",
            )
        ) or "login-submit" in url:
            return found(service, domain, method, profile_url="https://www.linkedin.com")

        if any(
            m in text
            for m in (
                "couldn't find",
                "could not find",
                "finner ikke",
                "gjenkjente ikke",
                "not find a linkedin",
            )
        ):
            return not_found(service, domain, method)

        if r.status_code == 429:
            return rate_limited(service, domain, method)

        return rate_limited(service, domain, method, extra={"reason": "ambiguous"})
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_lastfm(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Last.fm", "last.fm", "register"
    try:
        r = await client.post(
            "https://www.last.fm/join/partial/validate",
            headers=chrome_headers(
                Origin="https://www.last.fm",
                Referer="https://www.last.fm/join",
                **{"Content-Type": "application/x-www-form-urlencoded"},
            ),
            data={"email": email},
            timeout=12,
        )
        text = r.text.lower()
        if "already" in text or "in use" in text or "taken" in text:
            return found(service, domain, method, profile_url="https://www.last.fm")
        if r.status_code == 200:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_wordpress(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "WordPress.com", "wordpress.com", "register"
    try:
        r = await client.get(
            "https://public-api.wordpress.com/rest/v1.1/users/email-exists",
            params={"email": email},
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("exists"):
            return found(service, domain, method, profile_url="https://wordpress.com")
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_flickr(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Flickr", "flickr.com", "register"
    try:
        r = await client.post(
            "https://identity-api.flickr.com/migration",
            headers=chrome_headers(
                Origin="https://www.flickr.com",
                **{"Content-Type": "application/json"},
            ),
            json={"email": email},
            timeout=12,
        )
        text = r.text.lower()
        if "already" in text or "exists" in text:
            return found(service, domain, method, profile_url="https://www.flickr.com")
        if r.status_code in (200, 400, 404):
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_amazon(email: str, client: httpx.AsyncClient) -> ProbeResult:
    """Sjekker amazon.com — også relevant for nordiske brukere."""
    service, domain, method = "Amazon", "amazon.com", "login"
    try:
        signin = await client.get(
            "https://www.amazon.com/ap/signin",
            headers=chrome_headers(),
            timeout=12,
        )
        if signin.status_code != 200:
            return rate_limited(service, domain, method)

        import re

        form_match = re.search(
            r'<form[^>]*action="([^"]*)"[^>]*>(.*?)</form>',
            signin.text,
            re.DOTALL,
        )
        if not form_match:
            return rate_limited(service, domain, method)

        action = form_match.group(1).replace("&amp;", "&")
        fields = dict(re.findall(r'name="([^"]+)"\s+value="([^"]*)"', form_match.group(2)))
        fields["email"] = email

        r = await client.post(
            action if action.startswith("http") else f"https://www.amazon.com{action}",
            data=fields,
            headers=chrome_headers(),
            timeout=12,
            follow_redirects=True,
        )
        if "auth-password-missing-alert" in r.text or "ap_password" in r.text:
            return found(service, domain, method, profile_url="https://www.amazon.com")
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_tumblr(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Tumblr", "tumblr.com", "register"
    try:
        r = await client.post(
            "https://www.tumblr.com/api/v2/register/validate",
            headers=chrome_headers(
                Origin="https://www.tumblr.com",
                **{"Content-Type": "application/json"},
            ),
            json={"email": email},
            timeout=12,
        )
        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        errors = data.get("response", {}).get("errors", [])
        for err in errors:
            if "already" in str(err).lower():
                return found(service, domain, method, profile_url="https://www.tumblr.com")
        if r.status_code == 200 and not errors:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_firefox(email: str, client: httpx.AsyncClient) -> ProbeResult:
    """Mozilla/Firefox-konto — vanlig i Norden."""
    service, domain, method = "Firefox Account", "mozilla.org", "register"
    try:
        r = await client.post(
            "https://api.accounts.firefox.com/v1/account/status",
            headers=chrome_headers(**{"Content-Type": "application/json"}),
            json={"email": email},
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("exists"):
            return found(
                service,
                domain,
                method,
                profile_url="https://accounts.firefox.com",
            )
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})
