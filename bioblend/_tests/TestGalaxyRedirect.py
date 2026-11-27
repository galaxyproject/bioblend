"""
Tests that Galaxy credentials are not leaked when following redirects.

These tests do not need a Galaxy instance: they run against local HTTP servers
which record the requests they receive.
"""

from collections.abc import Iterator

import pytest
import requests
from pytest_httpserver import HTTPServer

from bioblend.galaxy import GalaxyInstance
from bioblend.galaxyclient import _Session

API_KEY = "secret-api-key"
TOKEN = "secret-token"


@pytest.fixture
def other_httpserver() -> Iterator[HTTPServer]:
    """
    HTTP server listening on a different port from ``httpserver``, i.e. on a
    different origin.
    """
    server = HTTPServer()
    server.start()
    yield server
    server.clear()
    server.stop()


def redirect(server: HTTPServer, location: str) -> None:
    server.expect_request("/redirect").respond_with_data("", status=302, headers={"Location": location})


def test_api_key_is_kept_on_same_origin_redirect(httpserver: HTTPServer) -> None:
    redirect(httpserver, httpserver.url_for("/target"))
    httpserver.expect_request("/target").respond_with_json({"ok": True})
    gi = GalaxyInstance(httpserver.url_for(""), key=API_KEY)
    r = gi.make_get_request(httpserver.url_for("/redirect"))
    assert r.status_code == 200
    assert [request.path for request, _ in httpserver.log] == ["/redirect", "/target"]
    for request, _ in httpserver.log:
        assert request.headers["x-api-key"] == API_KEY


@pytest.mark.parametrize("use_session", [False, True])
@pytest.mark.parametrize(
    ("key", "token", "header", "value"),
    [
        (API_KEY, None, "x-api-key", API_KEY),
        (None, TOKEN, "Authorization", f"Bearer {TOKEN}"),
    ],
    ids=["api_key", "token"],
)
def test_credentials_are_stripped_on_cross_origin_redirect(
    httpserver: HTTPServer,
    other_httpserver: HTTPServer,
    key: str | None,
    token: str | None,
    header: str,
    value: str,
    use_session: bool,
) -> None:
    redirect(httpserver, other_httpserver.url_for("/target"))
    other_httpserver.expect_request("/target").respond_with_json({"ok": True})
    gi = GalaxyInstance(httpserver.url_for(""), key=key, token=token)
    gi.use_session = use_session
    r = gi.make_get_request(httpserver.url_for("/redirect"))
    assert r.status_code == 200
    assert httpserver.log[0][0].headers[header] == value
    assert header not in other_httpserver.log[0][0].headers


@pytest.mark.parametrize(
    ("old_url", "new_url", "stripped"),
    [
        ("https://galaxy.example.org/a", "https://galaxy.example.org/b", False),
        ("http://galaxy.example.org/a", "https://galaxy.example.org/b", False),
        ("https://galaxy.example.org/a", "http://galaxy.example.org/b", True),
        ("https://galaxy.example.org/a", "https://storage.example.org/b", True),
    ],
    ids=["same_origin", "https_upgrade", "https_downgrade", "other_host"],
)
def test_rebuild_auth(old_url: str, new_url: str, stripped: bool) -> None:
    # Unit test of the header stripping, for the cases which would need a TLS
    # server to be tested end to end.
    response = requests.Response()
    response.request = requests.Request("GET", old_url, headers={"x-api-key": API_KEY}).prepare()
    prepared_request = requests.Request("GET", new_url, headers={"x-api-key": API_KEY}).prepare()
    _Session().rebuild_auth(prepared_request, response)
    assert ("x-api-key" not in prepared_request.headers) is stripped
