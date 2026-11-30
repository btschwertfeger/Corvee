#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import json
import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from click.testing import CliRunner

from corvee.cli.main import cli
from corvee.config import ProjectConfig
from corvee.timeutil import timestamp

_PUBLIC_KEYS = {
    "ref",
    "scope",
    "kind",
    "field",
    "old_value",
    "new_value",
    "body",
    "proof",
    "note",
    "actor",
    "session_id",
    "created_at",
}


def _log(runner: CliRunner, *args: str) -> list[dict[str, str | None]]:
    result = runner.invoke(cli, ["log", *args, "-o", "json"])
    assert result.exit_code == 0, result.output
    rows: list[dict[str, str | None]] = json.loads(result.output)
    return rows


def _comment(runner: CliRunner, actor: str, task_id: str, body: str) -> None:
    result = runner.invoke(cli, ["--actor", actor, "task", "comment", task_id, body])
    assert result.exit_code == 0, result.output


def _set_task_event_time(conn: sqlite3.Connection, task_id: int, when: str) -> None:
    """Pin every event of one task to `when`, so ordering never depends on the clock."""
    conn.execute("UPDATE task_events SET created_at = ? WHERE task_id = ?", (when, task_id))
    conn.commit()


def _set_fact_event_time(conn: sqlite3.Connection, fact_id: int, when: str) -> None:
    """Pin every event of one fact to `when`, so ordering never depends on the clock."""
    conn.execute("UPDATE fact_events SET created_at = ? WHERE fact_id = ?", (when, fact_id))
    conn.commit()


class TestLogFeed:
    def test_returns_task_and_fact_events_together(
        self,
        runner: CliRunner,
        project: ProjectConfig,
        add_task: Callable[[str], str],
        add_fact: Callable[[str], str],
    ) -> None:
        """A task comment and a fact verification both appear in one feed."""
        task_id = add_task("t")
        _comment(runner, "agent:a", task_id, "hello")
        fact_id = add_fact("x is true")
        runner.invoke(cli, ["fact", "verify", fact_id, "--proof", "ran y"])

        refs = {row["ref"] for row in _log(runner)}

        assert refs == {task_id, fact_id}

    def test_json_rows_carry_exactly_the_public_keys(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """Every row has the documented keys and none of the private sort keys."""
        add_task("t")

        rows = _log(runner)

        assert rows
        assert all(set(row) == _PUBLIC_KEYS for row in rows)

    def test_orders_newest_first_across_tasks_and_facts(
        self,
        runner: CliRunner,
        project: ProjectConfig,
        conn: sqlite3.Connection,
        add_task: Callable[[str], str],
        add_fact: Callable[[str], str],
    ) -> None:
        """Events from interleaved tasks and facts come back newest first."""
        first_task = add_task("first")
        fact = add_fact("x")
        second_task = add_task("second")
        _set_task_event_time(conn, 1, "2026-01-01T00:00:00.000Z")
        _set_fact_event_time(conn, 1, "2026-01-02T00:00:00.000Z")
        _set_task_event_time(conn, 2, "2026-01-03T00:00:00.000Z")

        refs = [row["ref"] for row in _log(runner)]

        assert refs == [second_task, fact, first_task]

    def test_reading_writes_nothing(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """Running `log` leaves a task's events and `updated_at` as they were."""
        task_id = add_task("t")
        before = runner.invoke(cli, ["task", "show", task_id, "-o", "json"]).output

        _log(runner)

        after = runner.invoke(cli, ["task", "show", task_id, "-o", "json"]).output
        assert after == before

    def test_empty_feed_prints_nothing_in_plain_text_and_an_array_in_json(
        self, runner: CliRunner, project: ProjectConfig
    ) -> None:
        """No events means empty stdout for the table and `[]` for JSON, both exit 0."""
        plain = runner.invoke(cli, ["log"])
        assert plain.exit_code == 0
        assert plain.output == ""
        assert _log(runner) == []


class TestLogFilters:
    def test_since_keeps_only_recent_events(
        self,
        runner: CliRunner,
        project: ProjectConfig,
        conn: sqlite3.Connection,
        add_task: Callable[[str], str],
    ) -> None:
        """`--since 1d` drops an event two days old and keeps one from now."""
        old = add_task("old")
        recent = add_task("recent")
        two_days_ago = timestamp(datetime.now(UTC) - timedelta(days=2))
        _set_task_event_time(conn, 1, two_days_ago)

        refs = [row["ref"] for row in _log(runner, "--since", "1d")]

        assert refs == [recent]
        assert old not in refs

    def test_since_rejects_a_malformed_duration(
        self, runner: CliRunner, project: ProjectConfig
    ) -> None:
        """`--since banana` is a usage error with the `invalid_duration` code."""
        result = runner.invoke(cli, ["log", "--since", "banana"])

        assert result.exit_code == 2
        assert json.loads(result.stderr)["error"]["code"] == "invalid_duration"

    def test_by_and_kind_combine_with_and(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """`--by` with `--kind` keeps only the one actor's comments."""
        task_id = add_task("t")
        _comment(runner, "agent:a", task_id, "from a")
        _comment(runner, "agent:b", task_id, "from b")

        rows = _log(runner, "--by", "agent:a", "--kind", "comment")

        assert [row["body"] for row in rows] == ["from a"]

    def test_short_aliases_match_the_long_options(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """`-y` is `--by` and `-K` is `--kind`."""
        task_id = add_task("t")
        _comment(runner, "agent:a", task_id, "from a")
        _comment(runner, "agent:b", task_id, "from b")

        rows = _log(runner, "-y", "agent:a", "-K", "comment")

        assert [row["body"] for row in rows] == ["from a"]

    def test_unknown_kind_is_a_usage_error(self, runner: CliRunner, project: ProjectConfig) -> None:
        """`--kind nonsense` exits 2."""
        assert runner.invoke(cli, ["log", "--kind", "nonsense"]).exit_code == 2

    def test_wide_output_is_a_usage_error(self, runner: CliRunner, project: ProjectConfig) -> None:
        """`log` rejects `-o wide`, which only the row-listing commands accept."""
        assert runner.invoke(cli, ["log", "-o", "wide"]).exit_code == 2


class TestLogLimit:
    def test_limit_applies_to_the_merged_feed(
        self,
        runner: CliRunner,
        project: ProjectConfig,
        conn: sqlite3.Connection,
        add_task: Callable[[str], str],
    ) -> None:
        """`--limit 1` returns the newest event even when it lives in the global database."""
        add_task("local")
        _set_task_event_time(conn, 1, "2026-01-01T00:00:00.000Z")
        added = runner.invoke(
            cli, ["task", "add", "global", "--description", "d", "--global", "-o", "json"]
        )
        global_id = json.loads(added.output)[0]["id"]

        rows = _log(runner, "--limit", "1")

        assert [row["ref"] for row in rows] == [global_id]

    def test_zero_limit_is_a_usage_error(self, runner: CliRunner, project: ProjectConfig) -> None:
        """`--limit 0` exits 2."""
        assert runner.invoke(cli, ["log", "--limit", "0"]).exit_code == 2


class TestLogScope:
    def test_merges_local_and_global_events(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A local and a global task each contribute events, labeled by scope."""
        local_id = add_task("local")
        added = runner.invoke(
            cli, ["task", "add", "global", "--description", "d", "--global", "-o", "json"]
        )
        global_id = json.loads(added.output)[0]["id"]

        scopes = {row["ref"]: row["scope"] for row in _log(runner)}

        assert scopes == {local_id: "local", global_id: "global"}

    def test_scope_narrows_the_feed(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """`--scope local` and `--scope global` each return only their own events."""
        local_id = add_task("local")
        added = runner.invoke(
            cli, ["task", "add", "global", "--description", "d", "--global", "-o", "json"]
        )
        global_id = json.loads(added.output)[0]["id"]

        assert [row["ref"] for row in _log(runner, "--scope", "local")] == [local_id]
        assert [row["ref"] for row in _log(runner, "-s", "global")] == [global_id]


class TestLogOutsideAProject:
    @pytest.fixture(autouse=True)
    def _no_project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        scratch = tmp_path / "scratch"
        scratch.mkdir()
        monkeypatch.chdir(scratch)

    def test_global_feed_works_from_an_uninitialized_directory(self, runner: CliRunner) -> None:
        """`--scope global` reads the global database where no project resolves."""
        added = runner.invoke(
            cli, ["task", "add", "renew", "--description", "d", "--global", "-o", "json"]
        )
        global_id = json.loads(added.output)[0]["id"]

        assert [row["ref"] for row in _log(runner, "--scope", "global")] == [global_id]

    def test_explicit_local_scope_without_a_project_exits_6(self, runner: CliRunner) -> None:
        """`--scope local` where no project resolves fails with `no_project`."""
        result = runner.invoke(cli, ["log", "--scope", "local"])

        assert result.exit_code == 6
        assert json.loads(result.stderr)["error"]["code"] == "no_project"

    def test_does_not_create_the_global_database(self, runner: CliRunner, tmp_path: Path) -> None:
        """A read never creates `~/.corvee/corvee.db`."""
        assert runner.invoke(cli, ["log"]).exit_code == 0
        assert not (tmp_path / "home" / ".corvee" / "corvee.db").exists()


class TestLogPlainText:
    def test_prints_one_line_per_event_led_by_the_timestamp_and_ref(
        self, runner: CliRunner, project: ProjectConfig, add_task: Callable[[str], str]
    ) -> None:
        """A comment line holds the timestamp, ref, actor, kind, and the comment text in order."""
        task_id = add_task("t")
        _comment(runner, "agent:a", task_id, "rate limit hit")
        (comment,) = _log(runner, "--kind", "comment")

        lines = runner.invoke(cli, ["log", "--kind", "comment"]).output.splitlines()

        assert len(lines) == 1
        assert lines[0].split(maxsplit=4) == [
            comment["created_at"],
            task_id,
            "agent:a",
            "comment",
            "rate limit hit",
        ]
