import json
import urllib.error
import urllib.request

from .errors import ApiError, AuthenticationError

DEFAULT_BASE = "https://www.krill-code.com"
ENDPOINTS = ("auth/me", "credits", "subscription")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Never forward the Cookie header to a redirected origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_cookie(cookie):
    if not cookie or any(ord(char) < 32 or ord(char) == 127 for char in cookie):
        raise AuthenticationError("invalid cookie header value")
    if not all(
        "=" in part and part.split("=", 1)[0].strip()
        for part in cookie.split(";")
    ):
        raise AuthenticationError("invalid cookie header value")


def api(base, cookie, path):
    if base != DEFAULT_BASE:
        raise ApiError("only the official Krill API origin is supported")
    if path not in ENDPOINTS:
        raise ApiError("unsupported API endpoint")
    validate_cookie(cookie)
    req = urllib.request.Request(
        base + "/api/" + path,
        headers={"Cookie": cookie, "Accept": "application/json"},
    )
    opener = urllib.request.build_opener(NoRedirectHandler())
    try:
        with opener.open(req, timeout=15) as resp:
            payload = json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise AuthenticationError("authentication failed") from exc
        if exc.code in (301, 302, 303, 307, 308):
            raise ApiError("GET /api/%s failed: redirect refused" % path)
        raise ApiError("GET /api/%s failed: HTTP %s" % (path, exc.code)) from exc
    except urllib.error.URLError as exc:
        raise ApiError("GET /api/%s failed: %s" % (path, exc.reason)) from exc
    except (ValueError, UnicodeError) as exc:
        raise ApiError("GET /api/%s returned invalid JSON" % path) from exc
    if not isinstance(payload, dict) or "data" not in payload:
        raise ApiError("GET /api/%s returned an unexpected response" % path)
    return payload


def fetch_all(base, cookie):
    return {name.split("/")[-1]: api(base, cookie, name) for name in ENDPOINTS}
