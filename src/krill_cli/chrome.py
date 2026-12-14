import os
import sys
import time
from pathlib import Path

from .cli import ChromeCookieError


def default_cookie_db():
    configured = os.environ.get("KRILL_CHROME_COOKIE_DB")
    if configured:
        return Path(configured).expanduser()
    config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return config / "google-chrome" / "Default" / "Cookies"


def read_chrome_cookies():
    if not sys.platform.startswith("linux"):
        raise ChromeCookieError("automatic Chrome reading is supported on Linux only")
    try:
        import browser_cookie3
    except ImportError as exc:
        raise ChromeCookieError(
            "Chrome cookie support needs browser-cookie3; install with "
            "'pip install browser-cookie3'"
        ) from exc

    path = default_cookie_db()
    if not path.is_file():
        raise ChromeCookieError("Chrome cookie database not found: %s" % path)
    try:
        jar = browser_cookie3.chrome(
            cookie_file=str(path),
            domain_name="krill-code.com",
        )
        values = {
            cookie.name: cookie.value
            for cookie in jar
            if cookie.domain in ("krill-code.com", ".krill-code.com")
            and cookie.name in ("krill_jwt", "_kfp")
            and cookie.value
            and (cookie.expires is None or cookie.expires > time.time())
        }
    except Exception as exc:
        raise ChromeCookieError(
            "cannot read Chrome Krill login state; unlock your keyring and sign in"
        ) from exc

    if not values.get("krill_jwt"):
        raise ChromeCookieError(
            "Chrome is missing the Krill login cookie; sign in at krill-code.com"
        )
    parts = [("krill_jwt", values["krill_jwt"])]
    if values.get("_kfp"):
        parts.append(("_kfp", values["_kfp"]))
    return "; ".join("%s=%s" % (name, value) for name, value in parts)
