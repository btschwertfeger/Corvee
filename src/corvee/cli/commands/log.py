#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import click

from corvee.cli.params import output_option
from corvee.cli.scope import fetch_merged
from corvee.constants import (
    EVENT_KINDS,
    SCOPE_FILTERS,
    EventKind,
    ScopeFilter,
    narrow_event_kind,
    narrow_output_format,
    narrow_scope_filter,
)
from corvee.db.events import EventFilter, list_events, sort_events
from corvee.output import emit_events
from corvee.timeutil import parse_duration, timestamp

EPILOG = """\
\b
Examples:
See what changed across tasks and facts, newest first:
  corvee log
Catch up on the last day, capped at a screenful:
  corvee log --since 1d --limit 20
Check what another actor did, as machine-readable output:
  corvee log --by agent:claude -o json
Find every comment on any task in the last week:
  corvee log --kind comment --since 7d -o json
Read only the events of the shared global database:
  corvee log --scope global -o json
"""


def log_events(
    scope_filter: ScopeFilter,
    *,
    since: str | None = None,
    by: str | None = None,
    kind: EventKind | None = None,
    actor: str | None = None,
    project_db_path: Path | None = None,
    local_available: bool | None = None,
) -> list[dict[str, Any]]:
    """Every task and fact event matching the filters, merged across scope and
    sorted newest first (`activity-log` spec). `since` is a duration such as
    `"1d"`. Capping is the caller's job: `--limit` applies after this merge,
    never per database. `actor`/`project_db_path`/`local_available`, given,
    thread through to `fetch_merged` the way `brief`'s section functions
    pass them, so the MCP surface reuses this with its own resolved config.
    """
    cutoff = timestamp(datetime.now(UTC) - parse_duration(since)) if since is not None else None
    filt = EventFilter(since=cutoff, by=by, kind=kind)
    events = sort_events(
        fetch_merged(
            scope_filter,
            lambda conn, s: list_events(conn, filt, scope=s),
            actor=actor,
            project_db_path=project_db_path,
            local_available=local_available,
        )
    )
    return [{key: value for key, value in e.items() if not key.startswith("_")} for e in events]


@click.command(epilog=EPILOG)
@click.option("--since", "-d", "since_duration", help="Only events within this duration.")
@click.option("--by", "-y", help="Only events by this actor.")
@click.option("--kind", "-K", type=click.Choice(EVENT_KINDS), default=None)
@click.option("--scope", "-s", "scope_filter", type=click.Choice(SCOPE_FILTERS), default="all")
@click.option("--limit", "-n", type=click.IntRange(min=1))
@output_option()
def log(
    since_duration: str | None,
    by: str | None,
    kind: str | None,
    scope_filter: str,
    limit: int | None,
    output_format: str,
) -> None:
    """What changed across tasks and facts: one event feed, newest first.

    Merges every task and fact event, so a resuming session sees what other
    actors did without opening each touched record.
    """
    events = log_events(
        narrow_scope_filter(scope_filter),
        since=since_duration,
        by=by,
        kind=narrow_event_kind(kind) if kind else None,
    )
    if limit is not None:
        events = events[:limit]
    emit_events(events, output=narrow_output_format(output_format))
