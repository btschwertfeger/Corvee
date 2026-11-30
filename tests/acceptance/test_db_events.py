#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import sqlite3
from typing import Any

from corvee.db.events import EventFilter, list_events, sort_events
from corvee.db.facts import insert_fact
from corvee.db.tasks import add_comment, insert_task

_EQUAL_TIME = "2026-01-01T00:00:00.000Z"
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


def _public(row: dict[str, Any]) -> set[str]:
    return {key for key in row if not key.startswith("_")}


def _pin_every_event_time(conn: sqlite3.Connection, created_at: str) -> None:
    """Give every task and fact event one `created_at`, forcing a tie."""
    conn.execute("UPDATE task_events SET created_at = ?", (created_at,))
    conn.execute("UPDATE fact_events SET created_at = ?", (created_at,))


class TestListEventsRowShape:
    def test_task_comment_row_carries_every_public_key(self, conn: sqlite3.Connection) -> None:
        """A task comment row has the shared keys, with the fact-only ones null."""
        task = insert_task(conn, title="t")
        add_comment(conn, task.id, "hello", "agent:a", "s1")

        (row,) = list_events(conn, EventFilter(kind="comment"))

        assert _public(row) == _PUBLIC_KEYS
        assert row["ref"] == f"TASK-{task.id}"
        assert row["scope"] == "local"
        assert row["body"] == "hello"
        assert row["actor"] == "agent:a"
        assert row["session_id"] == "s1"
        assert row["proof"] is None
        assert row["note"] is None

    def test_fact_verification_row_carries_every_public_key(self, conn: sqlite3.Connection) -> None:
        """A fact verification row has the shared keys, with the task-only ones null."""
        fact = insert_fact(conn, claim="x", actor="agent:a", proof="ran y")

        (row,) = list_events(conn, EventFilter(kind="verified"))

        assert _public(row) == _PUBLIC_KEYS
        assert row["ref"] == f"FACT-{fact.id}"
        assert row["proof"] == "ran y"
        assert row["body"] is None
        assert row["field"] is None

    def test_global_scope_labels_rows_with_the_global_ref(self, conn: sqlite3.Connection) -> None:
        """The `scope` argument decides the row's `scope` and the `GLOBAL` ref form."""
        task = insert_task(conn, title="t", actor="agent:a")

        (row,) = list_events(conn, EventFilter(), scope="global")

        assert row["scope"] == "global"
        assert row["ref"] == f"TASK-GLOBAL-{task.id}"

    def test_includes_created_events_of_tasks_and_facts(self, conn: sqlite3.Connection) -> None:
        """Task and fact `created` events both appear without any filter."""
        insert_task(conn, title="t", actor="agent:a")
        insert_fact(conn, claim="x", actor="agent:a")

        rows = list_events(conn, EventFilter())

        assert sorted(row["ref"][:4] for row in rows) == ["FACT", "TASK"]
        assert {row["kind"] for row in rows} == {"created"}


class TestListEventsFilters:
    def test_since_keeps_events_at_or_after_the_cutoff(self, conn: sqlite3.Connection) -> None:
        """`since` drops events older than the cutoff and keeps the boundary."""
        old = insert_task(conn, title="old", actor="agent:a")
        new = insert_task(conn, title="new", actor="agent:a")
        conn.execute(
            "UPDATE task_events SET created_at = '2026-01-01T00:00:00.000Z' WHERE task_id = ?",
            (old.id,),
        )
        conn.execute(
            "UPDATE task_events SET created_at = '2026-01-02T00:00:00.000Z' WHERE task_id = ?",
            (new.id,),
        )

        rows = list_events(conn, EventFilter(since="2026-01-02T00:00:00.000Z"))

        assert [row["ref"] for row in rows] == [f"TASK-{new.id}"]

    def test_by_matches_the_actor_exactly(self, conn: sqlite3.Connection) -> None:
        """`by` keeps only events whose actor equals the value."""
        task = insert_task(conn, title="t")
        add_comment(conn, task.id, "from a", "agent:a", None)
        add_comment(conn, task.id, "from ab", "agent:ab", None)

        rows = list_events(conn, EventFilter(by="agent:a"))

        assert [row["body"] for row in rows] == ["from a"]

    def test_kind_keeps_one_kind_across_tasks_and_facts(self, conn: sqlite3.Connection) -> None:
        """`kind` filters task and fact events alike."""
        insert_task(conn, title="t", actor="agent:a")
        insert_fact(conn, claim="x", actor="agent:a", proof="p")

        rows = list_events(conn, EventFilter(kind="created"))

        assert len(rows) == 2
        assert {row["kind"] for row in rows} == {"created"}

    def test_filters_combine_with_and(self, conn: sqlite3.Connection) -> None:
        """`by` and `kind` together keep only events matching both."""
        task = insert_task(conn, title="t", actor="agent:a")
        add_comment(conn, task.id, "from a", "agent:a", None)
        add_comment(conn, task.id, "from b", "agent:b", None)

        rows = list_events(conn, EventFilter(by="agent:a", kind="comment"))

        assert [row["body"] for row in rows] == ["from a"]

    def test_no_match_returns_an_empty_list(self, conn: sqlite3.Connection) -> None:
        """A filter nothing satisfies yields no rows."""
        insert_task(conn, title="t", actor="agent:a")

        assert list_events(conn, EventFilter(by="nobody")) == []


class TestEventOrdering:
    def test_newest_event_comes_first(self, conn: sqlite3.Connection) -> None:
        """Rows sort by `created_at` descending across tasks and facts."""
        task = insert_task(conn, title="t", actor="agent:a")
        fact = insert_fact(conn, claim="x", actor="agent:a")
        conn.execute(
            "UPDATE task_events SET created_at = '2026-01-01T00:00:00.000Z' WHERE task_id = ?",
            (task.id,),
        )
        conn.execute(
            "UPDATE fact_events SET created_at = '2026-01-02T00:00:00.000Z' WHERE fact_id = ?",
            (fact.id,),
        )

        refs = [row["ref"] for row in list_events(conn, EventFilter())]

        assert refs == [f"FACT-{fact.id}", f"TASK-{task.id}"]

    def test_task_event_precedes_fact_event_on_equal_timestamps(
        self, conn: sqlite3.Connection
    ) -> None:
        """With equal `created_at`, a task event sorts before a fact event."""
        task = insert_task(conn, title="t", actor="agent:a")
        fact = insert_fact(conn, claim="x", actor="agent:a")
        _pin_every_event_time(conn, _EQUAL_TIME)

        refs = [row["ref"] for row in list_events(conn, EventFilter())]

        assert refs == [f"TASK-{task.id}", f"FACT-{fact.id}"]

    def test_later_event_precedes_earlier_one_on_equal_timestamps(
        self, conn: sqlite3.Connection
    ) -> None:
        """With equal `created_at` in one record type, the higher event id comes first."""
        task = insert_task(conn, title="t")
        add_comment(conn, task.id, "first", "agent:a", None)
        add_comment(conn, task.id, "second", "agent:a", None)
        _pin_every_event_time(conn, _EQUAL_TIME)

        bodies = [row["body"] for row in list_events(conn, EventFilter())]

        assert bodies == ["second", "first"]

    def test_local_event_precedes_global_event_on_equal_timestamps(
        self, conn: sqlite3.Connection
    ) -> None:
        """With equal `created_at` across two databases, the local row sorts first."""
        insert_task(conn, title="t", actor="agent:a")
        _pin_every_event_time(conn, _EQUAL_TIME)
        global_rows = list_events(conn, EventFilter(), scope="global")
        local_rows = list_events(conn, EventFilter(), scope="local")

        merged = sort_events(global_rows + local_rows)

        assert [row["scope"] for row in merged] == ["local", "global"]
