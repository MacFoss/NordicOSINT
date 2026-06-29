import json
import random
import re
import string

import httpx

from .base import ProbeResult, chrome_headers, error, found, not_found, rate_limited


def _random_username(length: int = 12) -> str:
    chars = string.ascii_lowercase + string.digits
    return "".join(random.choice(chars) for _ in range(length))


async def check_twitter(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "X (Twitter)", "x.com", "register"
    try:
        r = await client.get(
            "https://api.twitter.com/i/users/email_available.json",
            params={"email": email},
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("taken"):
            return found(service, domain, method, profile_url="https://x.com")
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_spotify(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Spotify", "spotify.com", "register"
    try:
        r = await client.get(
            "https://spclient.wg.spotify.com/signup/public/v1/account",
            params={"validate": "1", "email": email},
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("status") == 20:
            return found(service, domain, method, profile_url="https://open.spotify.com")
        if data.get("status") == 1:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_pinterest(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Pinterest", "pinterest.com", "register"
    try:
        data_param = json.dumps({"options": {"email": email}, "context": {}})
        r = await client.get(
            "https://www.pinterest.com/_ngjs/resource/EmailExistsResource/get/",
            params={"source_url": "/", "data": data_param},
            headers=chrome_headers(),
            timeout=12,
        )
        body = r.json()
        resource = body.get("resource_response", {}).get("data")
        if resource is True:
            return found(service, domain, method, profile_url="https://www.pinterest.com")
        if resource is False:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_discord(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Discord", "discord.com", "register"
    payload = {
        "fingerprint": "",
        "email": email,
        "username": _random_username(20),
        "password": _random_username(24),
        "invite": None,
        "consent": True,
        "date_of_birth": "",
        "gift_code_sku_id": None,
        "captcha_key": None,
    }
    try:
        r = await client.post(
            "https://discord.com/api/v9/auth/register",
            headers=chrome_headers(
                Origin="https://discord.com",
                Referer="https://discord.com/register",
                **{"Content-Type": "application/json"},
            ),
            json=payload,
            timeout=12,
        )
        data = r.json()
        if data.get("captcha_key"):
            return rate_limited(service, domain, method, extra={"reason": "captcha"})
        errors = data.get("errors", {})
        email_errors = errors.get("email", {}).get("_errors", [])
        for err in email_errors:
            if err.get("code") == "EMAIL_ALREADY_REGISTERED":
                return found(service, domain, method, profile_url="https://discord.com")
        if r.status_code == 400 and not email_errors:
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def _meta_registration_check(
    email: str,
    client: httpx.AsyncClient,
    *,
    service: str,
    domain: str,
    signup_url: str,
    api_url: str,
) -> ProbeResult:
    method = "register"
    headers = chrome_headers(Origin=f"https://www.{domain}")
    try:
        page = await client.get(signup_url, headers=headers, timeout=12)
        if page.status_code != 200:
            return rate_limited(service, domain, method)

        match = re.search(r'{"config":{"csrf_token":"([^"]+)"', page.text)
        if not match:
            match = re.search(r'"csrf_token":"([^"]+)"', page.text)
        if not match:
            return rate_limited(service, domain, method)

        token = match.group(1)
        headers["x-csrftoken"] = token
        headers["x-requested-with"] = "XMLHttpRequest"
        data = {
            "email": email,
            "username": _random_username(16),
            "first_name": "",
            "opt_into_one_tap": "false",
        }
        r = await client.post(api_url, data=data, headers=headers, timeout=12)
        body = r.json()
        if body.get("status") == "fail" and "email" in body.get("errors", {}):
            code = body["errors"]["email"][0].get("code", "")
            if code in ("email_is_taken", "email_sharing_limit"):
                return found(
                    service,
                    domain,
                    method,
                    profile_url=f"https://www.{domain}",
                )
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_instagram(email: str, client: httpx.AsyncClient) -> ProbeResult:
    return await _meta_registration_check(
        email,
        client,
        service="Instagram",
        domain="instagram.com",
        signup_url="https://www.instagram.com/accounts/emailsignup/",
        api_url="https://www.instagram.com/api/v1/web/accounts/web_create_ajax/attempt/",
    )


async def check_facebook(email: str, client: httpx.AsyncClient) -> ProbeResult:
    return await _meta_registration_check(
        email,
        client,
        service="Facebook",
        domain="facebook.com",
        signup_url="https://www.facebook.com/reg/",
        api_url="https://www.facebook.com/api/v1/web/accounts/web_create_ajax/attempt/",
    )


async def check_reddit(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Reddit", "reddit.com", "register"
    try:
        r = await client.get(
            "https://www.reddit.com/api/check_email.json",
            params={"email": email},
            headers=chrome_headers(),
            timeout=12,
        )
        if r.status_code == 429:
            return rate_limited(service, domain, method)
        data = r.json()
        if data.get("valid") is False:
            return found(service, domain, method, profile_url="https://www.reddit.com")
        return not_found(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})


async def check_snapchat(email: str, client: httpx.AsyncClient) -> ProbeResult:
    service, domain, method = "Snapchat", "snapchat.com", "register"
    try:
        r = await client.post(
            "https://accounts.snapchat.com/accounts/v2/signup",
            headers=chrome_headers(
                Origin="https://accounts.snapchat.com",
                **{"Content-Type": "application/json"},
            ),
            json={
                "emailAddress": email,
                "password": _random_username(20),
                "birthday": "1990-01-01",
                "username": _random_username(10),
                "timeZone": "Europe/Oslo",
            },
            timeout=12,
        )
        text = r.text.lower()
        if "email already" in text or "already registered" in text:
            return found(service, domain, method, profile_url="https://www.snapchat.com")
        if r.status_code in (200, 400):
            return not_found(service, domain, method)
        return rate_limited(service, domain, method)
    except Exception as exc:
        return error(service, domain, method, extra={"error": str(exc)})
