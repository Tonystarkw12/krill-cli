import os
import sys
from pathlib import Path

from . import __version__
from .api import DEFAULT_BASE, fetch_all
from .errors import ApiError, AuthenticationError, KrillError
from .render import render_balance


class CookieResolutionError(KrillError):
    """No usable credential source was available."""


def cookie_file_path():
    return Path(os.environ.get(
        "KRILL_COOKIE_FILE", str(Path.home() / ".config" / "krill" / "cookie")
    )).expanduser()


class ChromeCookieError(CookieResolutionError):
    """Chrome login-state extraction failed."""


def read_cookie_file():
    path = cookie_file_path()
    try:
        cookie = path.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise CookieResolutionError("no cookie file at %s" % path) from exc
    except OSError as exc:
        raise CookieResolutionError("cannot read cookie file %s: %s" % (path, exc.strerror)) from exc
    if not cookie:
        raise CookieResolutionError("cookie file is empty: %s" % path)
    return cookie


def read_env_cookie():
    cookie = os.environ.get("KRILL_COOKIE", "").strip()
    if not cookie:
        raise CookieResolutionError("KRILL_COOKIE is empty")
    return cookie


def read_chrome_cookie():
    try:
        from .chrome import read_chrome_cookies
    except ImportError as exc:
        raise CookieResolutionError(
            "Chrome cookie support needs Linux dependencies; install with "
            "'pip install browser-cookie3'"
        ) from exc
    return read_chrome_cookies()


def collect_candidates(source):
    if source == "env":
        return [("KRILL_COOKIE", read_env_cookie)]
    if source == "file":
        return [("cookie file", read_cookie_file)]
    if source == "chrome":
        return [("Chrome", read_chrome_cookie)]
    return [
        ("KRILL_COOKIE", read_env_cookie),
        ("Chrome", read_chrome_cookie),
        ("cookie file", read_cookie_file),
    ]


def resolve_cookie(base, source):
    errors = []
    for label, read in collect_candidates(source):
        try:
            cookie = read()
        except CookieResolutionError as exc:
            errors.append("%s: %s" % (label, exc))
            continue
        try:
            data = fetch_all(base, cookie)
        except AuthenticationError:
            errors.append("%s: authentication failed (session expired)" % label)
            continue
        except ApiError:
            raise
        return data, label
    detail = "; ".join(errors)
    hint = " Open Krill in Chrome and sign in, or set KRILL_COOKIE."
    raise CookieResolutionError(
        "no authenticated cookie source found. %s.%s" % (detail, hint)
    )


def main(argv=None):
    import argparse
    import json

    p = argparse.ArgumentParser(
        prog="krill",
        description="Krill 中转站余额/额度查询 (krill-code.com)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例:\n"
               "  krill --balance      进度条视图\n"
               "  krill --json         原始 JSON（给脚本用）\n"
               "  krill                同 --balance\n\n"
               "自动鉴权：默认依次尝试 KRILL_COOKIE、Chrome、cookie 文件。\n"
               "Chrome 中登录 Krill 一次后，后续自动读取最新登录态。",
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument("--balance", action="store_true", help="查余额+今日额度进度条（默认）")
    g.add_argument("--json", action="store_true", help="输出三个端点的原始 JSON")
    g.add_argument("--version", action="version", version="%(prog)s " + __version__)
    p.add_argument(
        "--cookie-source",
        choices=("auto", "chrome", "file", "env"),
        default="auto",
        help="cookie 来源：auto（默认）、chrome、file、env",
    )
    args = p.parse_args(argv)

    try:
        data, _source = resolve_cookie(DEFAULT_BASE, args.cookie_source)
        if args.json:
            json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
            print()
        else:
            render_balance(data)
    except KrillError as exc:
        print("krill: %s" % exc, file=sys.stderr)
        return 1
    return 0
