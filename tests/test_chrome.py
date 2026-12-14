import sys

import pytest


@pytest.fixture(autouse=True)
def fake_cookie_db(tmp_path, monkeypatch):
    path = tmp_path / "Cookies"
    path.write_bytes(b"synthetic-test-database")
    monkeypatch.setenv("KRILL_CHROME_COOKIE_DB", str(path))


class FakeCookie:
    def __init__(self, name, value, domain, expires=None):
        self.name = name
        self.value = value
        self.domain = domain
        self.expires = expires


class FakeJar:
    def __init__(self, cookies):
        self._cookies = cookies

    def __iter__(self):
        return iter(self._cookies)


def test_reads_only_krill_cookies(monkeypatch):
    from krill_cli.chrome import read_chrome_cookies

    cookies = [
        FakeCookie("krill_jwt", "jwt-value", ".krill-code.com"),
        FakeCookie("_kfp", "fingerprint", ".krill-code.com"),
        FakeCookie("krill_jwt", "wrong-domain", "example.com"),
        FakeCookie("_kfp", "lookalike", "krill-code.com.evil.example"),
        FakeCookie("unrelated", "unrelated", ".krill-code.com"),
    ]
    monkeypatch.setitem(sys.modules, "browser_cookie3", type(
        "FakeBrowserCookie3", (), {"chrome": staticmethod(lambda **kwargs: FakeJar(cookies))}
    )())

    cookie = read_chrome_cookies()
    assert cookie == "; ".join(("krill_jwt=jwt-value", "_kfp=fingerprint"))


def test_kfp_is_optional(monkeypatch):
    from krill_cli.chrome import read_chrome_cookies

    cookies = [FakeCookie("krill_jwt", "jwt-value", ".krill-code.com")]
    monkeypatch.setitem(sys.modules, "browser_cookie3", type(
        "FakeBrowserCookie3", (), {"chrome": staticmethod(lambda **kwargs: FakeJar(cookies))}
    )())

    assert read_chrome_cookies() == "krill_jwt=jwt-value"


def test_missing_chrome_cookie_has_actionable_error(monkeypatch):
    from krill_cli.chrome import read_chrome_cookies
    from krill_cli.cli import ChromeCookieError

    cookies = [FakeCookie("_kfp", "fingerprint", ".krill-code.com")]
    monkeypatch.setitem(sys.modules, "browser_cookie3", type(
        "FakeBrowserCookie3", (), {"chrome": staticmethod(lambda **kwargs: FakeJar(cookies))}
    )())

    with pytest.raises(ChromeCookieError, match="Krill login cookie"):
        read_chrome_cookies()


def test_expired_chrome_cookie_is_not_returned(monkeypatch):
    from krill_cli.chrome import read_chrome_cookies
    from krill_cli.cli import ChromeCookieError

    cookies = [
        FakeCookie("krill_jwt", "expired", ".krill-code.com", expires=1),
        FakeCookie("_kfp", "fingerprint", ".krill-code.com"),
    ]
    monkeypatch.setitem(sys.modules, "browser_cookie3", type(
        "FakeBrowserCookie3", (), {"chrome": staticmethod(lambda **kwargs: FakeJar(cookies))}
    )())

    with pytest.raises(ChromeCookieError, match="Krill login cookie"):
        read_chrome_cookies()
