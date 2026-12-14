import io
from urllib.error import HTTPError

import pytest

from krill_cli import api
from krill_cli.errors import ApiError, AuthenticationError


def test_rejects_unofficial_origin():
    with pytest.raises(ApiError, match="official Krill"):
        api.fetch_all("http://127.0.0.1:8080", "krill_jwt=jwt-value")


def test_rejects_cookie_header_injection():
    with pytest.raises(AuthenticationError, match="invalid cookie"):
        api.fetch_all(api.DEFAULT_BASE, "krill_jwt=jwt-value\r\nX-Test: 1")


def test_rejects_redirect_without_following(monkeypatch):
    class FakeOpener:
        def open(self, req, timeout):
            raise HTTPError(req.full_url, 302, "Found", {}, io.BytesIO())

    monkeypatch.setattr(api.urllib.request, "build_opener", lambda handler: FakeOpener())
    with pytest.raises(ApiError, match="redirect refused"):
        api.api(api.DEFAULT_BASE, "krill_jwt=jwt-value", "auth/me")


def test_rejects_unexpected_response_shape(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"not-json"

    class FakeOpener:
        def open(self, req, timeout):
            return FakeResponse()

    monkeypatch.setattr(api.urllib.request, "build_opener", lambda handler: FakeOpener())
    with pytest.raises(ApiError, match="invalid JSON"):
        api.api(api.DEFAULT_BASE, "krill_jwt=jwt-value", "credits")
