"""
Tests on the payload ``WorkflowClient.invoke_workflow()`` sends.

These tests do not need a Galaxy instance: the POST request is mocked.
"""

from typing import Any
from unittest import mock

from bioblend.galaxy import GalaxyInstance

ON_COMPLETE = [
    {"github_dispatch": {"repository": "owner/repo", "event_type": "done"}},
    {"send_notification": {}},
]


def _invoke_payload(**kwargs: Any) -> dict[str, Any]:
    gi = GalaxyInstance(url="http://localhost:1", key="key")
    with mock.patch.object(gi, "make_post_request", return_value={}) as post:
        gi.workflows.invoke_workflow("wfid", history_id="hid", **kwargs)
    return post.call_args.kwargs["payload"]


def test_invoke_workflow_on_complete() -> None:
    assert _invoke_payload(on_complete=ON_COMPLETE)["on_complete"] == ON_COMPLETE


def test_invoke_workflow_without_on_complete() -> None:
    assert "on_complete" not in _invoke_payload()
