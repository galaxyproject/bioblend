"""Verify the HTTP payload used for uploads through the Galaxy Fetch API."""

from typing import Any

import pytest
from pytest_httpserver import HTTPServer

from bioblend.galaxy import GalaxyInstance


@pytest.mark.parametrize("deferred", [False, True])
def test_upload_from_url_posts_fetch_request(httpserver: HTTPServer, deferred: bool) -> None:
    instance = GalaxyInstance(httpserver.url_for("/galaxy"), key="test-key")
    source = "https://example.org/reads.txt"
    expected: dict[str, Any] = {"src": "url", "url": source, "ext": "auto", "dbkey": "?", "deferred": deferred}
    options: dict[str, Any] = {}
    if deferred:
        hashes = [{"hash_function": "SHA-256", "hash_value": "f" * 64}]
        options = {"file_type": "txt", "dbkey": "hg19", "file_name": "reads", "hashes": hashes}
        expected.update({"ext": "txt", "dbkey": "hg19", "name": "reads", "hashes": hashes})
    response = {"outputs": [{"id": "dataset-id"}], "jobs": [{"id": "job-id"}]}
    httpserver.expect_oneshot_request(
        "/galaxy/api/tools/fetch",
        method="POST",
        json={"history_id": "history-id", "targets": [{"destination": {"type": "hdas"}, "elements": [expected]}]},
    ).respond_with_json(response)
    assert instance.tools.upload_from_url(source, "history-id", deferred=deferred, **options) == response
    httpserver.check_assertions()
