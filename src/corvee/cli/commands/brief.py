#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import click

from corvee.actor import resolve_actor
from corvee.cli.context import corvee_context
from corvee.cli.params import output_option
from corvee.cli.scope import fetch_merged, sort_facts, sort_tasks
from corvee.config import project_exists
from corvee.constants import (
    DEFAULT_STALE_DURATION,
    LIST_TABLE_DEFAULT_FIELDS,
    LIST_TABLE_WIDE_FIELDS,
    SCOPE_FILTERS,
    Scope,
    ScopeFilter,
    narrow_output_format,
    narrow_scope_filter,
)
from corvee.db.events import get_last_comment
from corvee.db.facts import FactFilter, list_facts
from corvee.db.labels import list_labels_with_counts
from corvee.db.tasks import TaskFilter, TaskRow, list_tasks, mine_tasks, ready_tasks
from corvee.output import fact_table, render_table, task_plain_text_row
from corvee.timeutil import parse_duration, timestamp

READY_LIMIT = 5
FACTS_LIMIT = 5

EPILOG = """\
\b
Examples:
Reorient at the start of a session in one call:
  corvee brief
See the claim/assignment/timestamp columns the default table drops:
  corvee brief -o wide
Get the same snapshot as machine-readable output:
  corvee brief -o json
See the machine-wide backlog alongside this project's:
  corvee brief --scope all -o json
Check only what's filed in the shared global database:
  corvee brief --scope global -o json
"""


def mine_section(
    scope_filter: ScopeFilter,
    *,
    actor: str | None = None,
    project_db_path: Path | None = None,
    local_available: bool | None = None,
) -> list[dict[str, Any]]:
    """Open tasks claimed by (or assigned and unclaimed to) `actor`, each
    with its last comment. `actor`, omitted, resolves ambiently
    (`resolve_actor()`, the CLI's own `$CORVEE_ACTOR`/`--actor`); the MCP
    surface passes its already-resolved `ServerConfig.actor` instead
    (`mcp-process-model` spec). `project_db_path`/`local_available`, given, thread
    through to `fetch_merged` the same way -- `project_db_path` is the MCP
    surface's own already-resolved project db path, used verbatim instead
    of a fresh `resolve_project` per call (TASK-37).
    """
    resolved_actor = actor or resolve_actor()

    def fetch(conn: sqlite3.Connection, s: Scope) -> list[tuple[TaskRow, dict[str, Any] | None]]:
        tasks = mine_tasks(conn, resolved_actor, scope=s)
        return [(task, get_last_comment(conn, task.id)) for task in tasks]

    pairs = fetch_merged(
        scope_filter,
        fetch,
        actor=resolved_actor,
        project_db_path=project_db_path,
        local_available=local_available,
    )
    pairs.sort(key=lambda p: p[0].id, reverse=True)
    pairs.sort(key=lambda p: p[0].claimed_at or "", reverse=True)
    results = []
    for task, last_comment in pairs:
        detail = task.to_dict()
        detail["last_comment"] = last_comment
        results.append(detail)
    return results


def ready_section(
    scope_filter: ScopeFilter,
    *,
    actor: str | None = None,
    project_db_path: Path | None = None,
    local_available: bool | None = None,
) -> list[dict[str, Any]]:
    """Up to `READY_LIMIT` unclaimed, open, unblocked tasks. See
    `mine_section` for the `actor`/`project_db_path`/`local_available`
    parameters.
    """
    tasks = sort_tasks(
        fetch_merged(
            scope_filter,
            lambda conn, s: ready_tasks(conn, scope=s),
            actor=actor,
            project_db_path=project_db_path,
            local_available=local_available,
        )
    )
    return [t.to_dict() for t in tasks[:READY_LIMIT]]


def stale_section(
    scope_filter: ScopeFilter,
    *,
    actor: str | None = None,
    project_db_path: Path | None = None,
    local_available: bool | None = None,
) -> list[dict[str, Any]]:
    """Tasks whose claim has gone stale. See `mine_section` for the
    `actor`/`project_db_path`/`local_available` parameters.
    """
    cutoff = timestamp(datetime.now(UTC) - parse_duration(DEFAULT_STALE_DURATION))
    filt = TaskFilter(stale_before=cutoff)
    tasks = sort_tasks(
        fetch_merged(
            scope_filter,
            lambda conn, s: list_tasks(conn, filt, scope=s),
            actor=actor,
            project_db_path=project_db_path,
            local_available=local_available,
        )
    )
    return [t.to_dict() for t in tasks]


def facts_section(
    scope_filter: ScopeFilter,
    *,
    actor: str | None = None,
    project_db_path: Path | None = None,
    local_available: bool | None = None,
) -> list[dict[str, Any]]:
    """Up to `FACTS_LIMIT` newest non-retracted facts. See `mine_section`
    for the `actor`/`project_db_path`/`local_available` parameters.
    """
    facts = sort_facts(
        fetch_merged(
            scope_filter,
            lambda conn, s: list_facts(conn, FactFilter(), scope=s),
            actor=actor,
            project_db_path=project_db_path,
            local_available=local_available,
        )
    )
    return [f.to_dict() for f in facts[:FACTS_LIMIT]]


STAGE_LABEL_PREFIX = "stage/"


def labels_section(
    *,
    actor: str | None = None,
    project_db_path: Path | None = None,
    has_project: bool | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The local project's label vocabulary, split into ordinary labels and
    `stage/<name>`-prefixed ones — never merged across scope, the same
    restriction `task labels` already has (`local-global-scope` spec).

    Stages are a labeling convention, not a separate schema concept, but an
    agent scanning `brief` at session start needs to tell a project's stage
    vocabulary apart from its ordinary tags without parsing names itself.

    Empty, not an error, when no local project resolves — `brief`'s other
    three sections already degrade the same way for a purely-global call
    (`local-global-scope` spec), and `labels` is an auxiliary section of that same call, not a
    separate ask for local data the way standalone `task labels` is.
    `has_project`, given, is used verbatim instead of the ambient
    `project_exists()` check, the same override `mine_section` and its
    siblings take as `local_available`. `project_db_path`, given, is
    `corvee_context`'s own override, same as its sibling sections.
    """
    available = project_exists() if has_project is None else has_project
    if not available:
        return [], []
    with corvee_context(write=False, actor=actor, project_db_path=project_db_path) as ctx:
        rows = list_labels_with_counts(ctx.conn)
    labels = []
    stages = []
    for name, count in rows:
        entry = {"name": name, "task_count": count}
        (stages if name.startswith(STAGE_LABEL_PREFIX) else labels).append(entry)
    return labels, stages


@click.command(epilog=EPILOG)
@click.option("--scope", "-s", "scope_filter", type=click.Choice(SCOPE_FILTERS), default="all")
@output_option(wide=True)
def brief(scope_filter: str, output_format: str) -> None:
    """Session-start snapshot: claimed and ready tasks, stale claims, newest facts, labels.

    Combines `task mine`, `task ready`, `task list --stale`, the newest
    `fact list` rows and `task labels` into one read-only call. `task
    labels` is split into `labels` and `stages` -- a label named
    `stage/<name>` counts toward `stages` instead.
    """
    output = narrow_output_format(output_format)
    scope = narrow_scope_filter(scope_filter)
    labels, stages = labels_section()
    sections = {
        "mine": mine_section(scope),
        "ready": ready_section(scope),
        "stale": stale_section(scope),
        "facts": facts_section(scope),
        "labels": labels,
        "stages": stages,
    }
    if output == "json":
        click.echo(json.dumps(sections))
        return
    task_columns = LIST_TABLE_WIDE_FIELDS if output == "wide" else LIST_TABLE_DEFAULT_FIELDS
    blocks = [
        f"{name}:\n{render_table(plain_rows, default_fields=task_columns)}"
        for name in ("mine", "ready", "stale")
        if (plain_rows := [task_plain_text_row(row) for row in sections[name]])
    ]
    if sections["facts"]:
        blocks.append(f"facts:\n{fact_table(sections['facts'], output=output)}")
    for name in ("labels", "stages"):
        if sections[name]:
            blocks.append(f"{name}:\n{render_table(sections[name], fields=('name', 'task_count'))}")
    click.echo("\n\n".join(blocks))
