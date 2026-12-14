import io
import json
from urllib.request import Request


TEST_COOKIE = "krill_jwt=test; _kfp=test-fingerprint"


def response(payload):
    return io.BytesIO(json.dumps(payload).encode())


def test_balance_reads_all_endpoints_and_renders_quota(monkeypatch, capsys):
    from krill_cli.cli import main

    payloads = {
        "https://www.krill-code.com/api/auth/me": {
            "data": {"email": "user@example.com"}
        },
        "https://www.krill-code.com/api/credits": {
            "data": {"balance_usd": 12.5, "welfare_balance_usd": 1.25}
        },
        "https://www.krill-code.com/api/subscription": {
            "data": {
                "subscriptions": [
                    {
                        "plan": {"name": "Daily"},
                        "quota": {
                            "used_usd": 25,
                            "daily_limit_usd": 100,
                            "remaining_usd": 75,
                            "window_reset_at": "2026-12-15T00:00:00Z",
                        },
                        "subscription_end_at": "2026-12-31T00:00:00Z",
                        "total_remaining_usd": 300,
                    }
                ]
            }
        },
    }
    requests = []

    def fake_urlopen(self, req, timeout=None):
        assert isinstance(req, Request)
        assert req.get_header("Cookie") == TEST_COOKIE
        requests.append(req.full_url)
        return response(payloads[req.full_url])

    monkeypatch.setenv("KRILL_COOKIE", TEST_COOKIE)
    monkeypatch.delenv("KRILL_BASE", raising=False)
    monkeypatch.setattr("krill_cli.api.urllib.request.OpenerDirector.open", fake_urlopen)

    assert main(["--balance"]) == 0
    output = capsys.readouterr().out
    assert "user@example.com" in output
    assert "Daily" in output
    assert "75.00" in output
    assert "充值余额: 12.50 USD" in output
    assert "福利金 1.25" in output
    assert requests == list(payloads)


def test_json_mode_emits_raw_api_responses(monkeypatch, capsys):
    from krill_cli.cli import main

    payload = {"data": {"value": 1}}
    monkeypatch.setenv("KRILL_COOKIE", TEST_COOKIE)
    monkeypatch.setattr("krill_cli.cli.fetch_all", lambda base, cookie: {
        "me": payload, "credits": payload, "subscription": payload,
    })

    assert main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "me": payload, "credits": payload, "subscription": payload,
    }


def test_missing_cookie_returns_actionable_error(monkeypatch, capsys):
    from krill_cli.cli import CookieResolutionError, main

    monkeypatch.delenv("KRILL_COOKIE", raising=False)
    monkeypatch.setenv("KRILL_COOKIE_FILE", "/nonexistent/krill-cookie")
    monkeypatch.setattr("krill_cli.cli.read_chrome_cookie", lambda: (_ for _ in ()).throw(
        CookieResolutionError("no Chrome cookie")
    ))

    assert main(["--cookie-source", "file"]) == 1
    assert "no cookie file" in capsys.readouterr().err


def test_expired_cookie_is_reported_without_traceback(monkeypatch, capsys):
    from krill_cli.cli import main
    from krill_cli.errors import AuthenticationError

    monkeypatch.setenv("KRILL_COOKIE", TEST_COOKIE)

    def reject(base, cookie):
        raise AuthenticationError("authentication failed")

    monkeypatch.setattr("krill_cli.cli.fetch_all", reject)
    assert main(["--cookie-source", "env"]) == 1
    error = capsys.readouterr().err
    assert "session expired" in error
    assert "Traceback" not in error


def test_auto_mode_falls_back_to_file_after_expired_env_cookie(monkeypatch, capsys):
    from krill_cli.cli import CookieResolutionError, main
    from krill_cli.errors import AuthenticationError

    expired_cookie = "; ".join(("krill_jwt=expired", "_kfp=test-fingerprint"))
    monkeypatch.setenv("KRILL_COOKIE", expired_cookie)
    monkeypatch.setenv("KRILL_COOKIE_FILE", "/fake/cookie")
    monkeypatch.setattr("krill_cli.cli.read_cookie_file", lambda: TEST_COOKIE)

    def no_chrome():
        raise CookieResolutionError("no Chrome session")

    def fetch(base, cookie):
        if "expired" in cookie:
            raise AuthenticationError("authentication failed")
        return {"me": {"data": {}}, "credits": {"data": {}}, "subscription": {"data": {}}}

    monkeypatch.setattr("krill_cli.cli.read_chrome_cookie", no_chrome)
    monkeypatch.setattr("krill_cli.cli.fetch_all", fetch)
    assert main([]) == 0
    assert "(no active subscription)" in capsys.readouterr().out
