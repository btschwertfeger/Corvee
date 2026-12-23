#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import json
from collections.abc import Callable
from typing import Any

from click.testing import CliRunner

from corvee.cli.main import cli
from corvee.config import ProjectConfig


def _link(runner: CliRunner, parent: str, child: str) -> None:
    runner.invoke(cli, ["task", "link", parent, child, "--relation", "parent_of"])


def _tree(runner: CliRunner, ref: str, *filters: str) -> dict[str, Any]:
    result = runner.invoke(cli, ["task", "tree", ref, *filters, "-o", "json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


class TestTaskTreeFilters:
    def test_state_filter_omits_non_matching_leaves(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A descendant that neither matches nor leads to a match is left out."""
        root = add_task("root")
        open_child = add_task("open child")
        done_child = add_task("done child")
        _link(runner, root, open_child)
        _link(runner, root, done_child)
        runner.invoke(cli, ["task", "update", done_child, "--state", "done"])

        payload = _tree(runner, root, "--state", "open")
        assert [c["id"] for c in payload["children"]] == [open_child]

    def test_non_matching_ancestor_stays_as_connector(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A match stays reachable through ancestors that do not match, in both output formats."""
        root = add_task("root")
        middle = add_task("middle")
        leaf = add_task("leaf")
        _link(runner, root, middle)
        _link(runner, middle, leaf)
        runner.invoke(cli, ["task", "update", leaf, "--priority", "high"])

        payload = _tree(runner, root, "--priority", "high")
        assert payload["children"][0]["id"] == middle
        assert [c["id"] for c in payload["children"][0]["children"]] == [leaf]

        result = runner.invoke(cli, ["task", "tree", root, "--priority", "high"])
        assert [line.split()[0] for line in result.output.splitlines()] == [root, middle, leaf]

    def test_root_is_shown_even_when_it_does_not_match(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """The id named on the command line is exempt from the filters."""
        root = add_task("root")

        payload = _tree(runner, root, "--type", "bug")
        assert payload["id"] == root
        assert payload["children"] == []

    def test_repeated_labels_and_other_filters_combine_with_and(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A node must satisfy every filter, including every repeated --label."""
        root = add_task("root")
        one_label = add_task("one label")
        both_labels = add_task("both labels")
        both_labels_bug = add_task("both labels bug")
        for child in (one_label, both_labels, both_labels_bug):
            _link(runner, root, child)
            runner.invoke(cli, ["task", "label", child, "--add", "api"])
        for child in (both_labels, both_labels_bug):
            runner.invoke(cli, ["task", "label", child, "--add", "urgent"])
        runner.invoke(cli, ["task", "update", both_labels_bug, "--type", "bug"])

        payload = _tree(runner, root, "--label", "API", "--label", "urgent", "--type", "bug")
        assert [c["id"] for c in payload["children"]] == [both_labels_bug]

    def test_state_filter_uses_the_displayed_state_like_task_list(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """An open task with an open blocker matches `blocked`, not `open`, and prints as stored."""
        root = add_task("root")
        child = add_task("child")
        blocker = add_task("blocker")
        _link(runner, root, child)
        runner.invoke(cli, ["task", "link", blocker, child, "--relation", "blocks"])

        assert _tree(runner, root, "--state", "open")["children"] == []
        blocked = _tree(runner, root, "--state", "blocked")["children"]
        assert [(c["id"], c["state"]) for c in blocked] == [(child, "open")]


class TestTaskTree:
    def test_leaf_task_has_no_children(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A task with no parent_of children returns itself with an empty children list."""
        task_id = add_task("solo")
        result = runner.invoke(cli, ["task", "tree", task_id, "-o", "json"])
        assert result.exit_code == 0
        payload = json.loads(result.output)
        assert payload["id"] == task_id
        assert payload["children"] == []

    def test_nested_subtree_shape(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A multi-level tree nests correctly, and includes descendants of every state."""
        root = add_task("root")
        done_child = add_task("done child")
        in_progress_child = add_task("in progress child")
        grandchild = add_task("grandchild")
        _link(runner, root, done_child)
        _link(runner, root, in_progress_child)
        _link(runner, in_progress_child, grandchild)
        runner.invoke(cli, ["task", "update", done_child, "--state", "done"])
        runner.invoke(cli, ["task", "update", in_progress_child, "--state", "in_progress"])

        result = runner.invoke(cli, ["task", "tree", root, "-o", "json"])
        payload = json.loads(result.output)
        assert payload["id"] == root
        assert payload["state"] == "open"
        child_ids = {c["id"] for c in payload["children"]}
        assert child_ids == {done_child, in_progress_child}
        done_node = next(c for c in payload["children"] if c["id"] == done_child)
        assert done_node["state"] == "done"
        assert done_node["children"] == []
        in_progress_node = next(c for c in payload["children"] if c["id"] == in_progress_child)
        assert in_progress_node["state"] == "in_progress"
        assert [c["id"] for c in in_progress_node["children"]] == [grandchild]

    def test_missing_task_exits_three(self, runner: CliRunner, project: ProjectConfig) -> None:
        """A tree rooted at a nonexistent id exits 3, same as `task show`."""
        result = runner.invoke(cli, ["task", "tree", "TASK-99", "-o", "json"])
        assert result.exit_code == 3

    def test_plain_text_indents_by_depth(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """Plain-text output is an indented ASCII tree, deeper levels indented further."""
        root = add_task("root")
        child = add_task("child")
        _link(runner, root, child)

        result = runner.invoke(cli, ["task", "tree", root])
        assert result.exit_code == 0
        lines = result.output.splitlines()
        assert lines[0].startswith(f"{root} [open]")
        assert lines[1].startswith(f"  {child} [open]")

    def test_hand_crafted_cycle_terminates_instead_of_hanging(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A parent_of cycle (only reachable via a hand-edited database) must not
        hang the traversal -- the same visited-set protection cascade_cancel_
        descendants and doctor's cycle detection already apply.
        """
        a = add_task("a")
        b = add_task("b")
        _link(runner, a, b)
        # Hand-craft the cycle back to `a`, bypassing the insert-time cycle guard.
        from corvee.db.connection import open_connection

        conn = open_connection(project.db_path)
        conn.execute(
            "INSERT INTO task_links (source_id, target_id, relation) VALUES (?, ?, 'parent_of')",
            (int(b.removeprefix("TASK-")), int(a.removeprefix("TASK-"))),
        )
        conn.commit()
        conn.close()

        result = runner.invoke(cli, ["task", "tree", a, "-o", "json"])
        assert result.exit_code == 0
        payload = json.loads(result.output)
        assert payload["id"] == a
        assert [c["id"] for c in payload["children"]] == [b]
        assert payload["children"][0]["children"] == []
