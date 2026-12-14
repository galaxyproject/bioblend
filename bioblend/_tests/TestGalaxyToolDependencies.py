"""
Test functions in bioblend.galaxy.tool_dependencies
"""

from typing import Any

import pytest
from pytest_httpserver import HTTPServer

from bioblend.galaxy import GalaxyInstance
from . import (
    GalaxyTestBase,
)


@pytest.mark.parametrize(
    ("index", "expected_index_params"),
    [
        (0, ["0"]),
        (1, ["1"]),
        ("0", ["0"]),
        ("1", ["1"]),
        (None, []),
    ],
)
def test_summarize_toolbox_index_param(
    httpserver: HTTPServer,
    index: Any,
    expected_index_params: list[str],
) -> None:
    httpserver.expect_request(
        "/api/dependency_resolvers/toolbox",
        method="GET",
    ).respond_with_json([])

    gi = GalaxyInstance(httpserver.url_for(""), key="fake-key")
    assert gi.tool_dependencies.summarize_toolbox(index=index) == []
    assert len(httpserver.log) == 1
    assert httpserver.log[0][0].args.getlist("index") == expected_index_params


class TestGalaxyToolDependencies(GalaxyTestBase.GalaxyTestBase):
    def test_summarize_toolbox(self):
        toolbox_summary = self.gi.tool_dependencies.summarize_toolbox()
        assert isinstance(toolbox_summary, list)
        assert len(toolbox_summary) > 0

        toolbox_summary_by_tool = self.gi.tool_dependencies.summarize_toolbox(index_by="tools")
        assert isinstance(toolbox_summary_by_tool, list)
        assert len(toolbox_summary_by_tool) > 0
        assert isinstance(toolbox_summary_by_tool[0], dict)
        assert "tool_ids" in toolbox_summary_by_tool[0]
        assert isinstance(toolbox_summary_by_tool[0]["tool_ids"], list)
        tool_id = toolbox_summary_by_tool[0]["tool_ids"][0]

        toolbox_summary_select_tool_ids = self.gi.tool_dependencies.summarize_toolbox(
            index_by="tools", tool_ids=[tool_id]
        )
        assert isinstance(toolbox_summary_select_tool_ids, list)
        assert len(toolbox_summary_select_tool_ids) == 1
        assert toolbox_summary_select_tool_ids[0]["tool_ids"][0] == tool_id

    def test_unused_dependency_paths(self):
        unused_paths = self.gi.tool_dependencies.unused_dependency_paths()
        assert isinstance(unused_paths, list)

    def test_delete_unused_dependency_paths(self):
        self.gi.tool_dependencies.delete_unused_dependency_paths(paths=[])
