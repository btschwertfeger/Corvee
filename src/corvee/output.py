#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import json
import unicodedata
from collections.abc import Callable, Sequence
from typing import Any

import click

from corvee.constants import (
    FACT_CLAIM_TABLE_WIDTH,
    FACT_LIST_FIELDS,
    FACT_LIST_TABLE_DEFAULT_FIELDS,
    FACT_LIST_TABLE_WIDE_FIELDS,
    LIST_FIELDS,
    LIST_TABLE_DEFAULT_FIELDS,
    LIST_TABLE_WIDE_FIELDS,
    OutputFormat,
)
from corvee.errors import CorveeError


def filter_fields(task: dict[str, Any], fields: Sequence[str] | None) -> dict[str, Any]:
    """Project `task` down to `fields`, preserving the requested order.

    None means no projection — the full documented shape.
    """
    if fields is None:
        return task
    return {field: task[field] for field in fields}


def _display_width(text: str) -> int:
    """Terminal cells `text` occupies.

    East Asian wide and fullwidth characters take two cells and a combining
    mark takes none, so len() pads a cell short or long and every column
    after it loses its header.
    """
    return sum(
        (
            0
            if unicodedata.combining(char)
            else 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        )
        for char in text
    )


def _truncate_display(text: str, width: int) -> str:
    """`text` cut to at most `width` terminal cells, ending in `...` when cut."""
    if _display_width(text) <= width:
        return text
    kept = ""
    for char in text:
        if _display_width(kept + char) > width - 3:
            break
        kept += char
    return kept + "..."


def _pad(text: str, width: int) -> str:
    """`text` left-aligned in `width` terminal cells, str.ljust by display width."""
    return text + " " * (width - _display_width(text))


def render_table(
    tasks: Sequence[dict[str, Any]],
    fields: Sequence[str] | None = None,
    *,
    default_fields: Sequence[str] = LIST_FIELDS,
) -> str:
    """Fixed-width table of `tasks`, showing `fields` or `default_fields`."""
    if not tasks:
        return ""
    columns = list(fields) if fields is not None else list(default_fields)
    rows = [
        [
            (
                str(value).replace("\r\n", " ").replace("\n", " ")
                if (value := task.get(column, "")) is not None
                else ""
            )
            for column in columns
        ]
        for task in tasks
    ]
    widths = [
        max(_display_width(column), *(_display_width(row[i]) for row in rows))
        for i, column in enumerate(columns)
    ]
    header = "  ".join(_pad(column.upper(), widths[i]) for i, column in enumerate(columns))
    lines = [header]
    for row in rows:
        lines.append("  ".join(_pad(cell, widths[i]) for i, cell in enumerate(row)))
    return "\n".join(lines)


def render_detail_header(
    row: dict[str, Any],
    columns: Sequence[str],
    *,
    block_field: str,
) -> str:
    """Markdown-style `field: value` lines for one record — the single-record
    replacement for `render_table`'s fixed-width row, which overflows once a
    long free-text column (`description`/`proof`) is included.

    `block_field` is rendered as its own labeled block below the flat fields
    instead of inline, and only when it's actually one of `columns` — a
    caller that projected it out via `--fields` keeps it out here too.
    """
    flat_columns = [column for column in columns if column != block_field]
    lines = [
        f"{column}: {value}" if (value := row.get(column, "")) is not None else f"{column}: (none)"
        for column in flat_columns
    ]
    if block_field in columns:
        value = row.get(block_field)
        lines.append("")
        lines.append(f"{block_field}:")
        lines.append(str(value) if value not in (None, "") else "(none)")
    return "\n".join(lines)


def _format_event_line(event: dict[str, Any], *, ref: str | None = None) -> str:
    """One human-readable line for a task_events/fact_events row.

    Each `kind` carries its payload in a different column (`body` for a
    comment, `old_value`/`new_value` for a field change or revision, `proof`
    for a verification, `note` for an unverify/retract) — this is the one
    place that knows how to read each kind back out. `ref`, given, names the
    record the event belongs to (`log`, whose lines mix records), and lands
    right after the timestamp.
    """
    kind = event["kind"]
    detail = ""
    if kind == "comment":
        detail = event.get("body") or ""
    elif kind == "field_change":
        detail = f"{event.get('field')}: {event.get('old_value')} -> {event.get('new_value')}"
    elif kind == "created":
        detail = event.get("new_value") or ""
    elif kind == "revised":
        detail = f"{event.get('old_value')!r} -> {event.get('new_value')!r}"
    elif kind == "verified":
        detail = f"proof: {event.get('proof')}"
    elif kind in ("unverified", "retracted"):
        detail = event.get("note") or ""
    parts = [event["created_at"], *([ref] if ref else []), event["actor"], kind]
    if detail:
        parts.append(detail)
    return "  ".join(parts)


def render_detail_sections(row: dict[str, Any]) -> str:
    """Human-readable labels/links/subtasks/events sections for `task show` and
    `fact show`'s plain-text output.

    `render_table` only ever shows flat columns, so these nested keys (added
    on top of the base task/fact shape only by the `show` commands) would
    otherwise be visible in `-o json` output only.
    """
    lines: list[str] = []
    if "labels" in row:
        lines.append(f"labels: {', '.join(row['labels']) or '(none)'}")
    if "links" in row:
        links = row["links"]
        if links:
            lines.append("links:")
            lines.extend(
                f"  {link['direction']} {link['relation']} {link['task_id']}" for link in links
            )
        else:
            lines.append("links: (none)")
    if "subtasks" in row:
        lines.append(f"subtasks: {', '.join(row['subtasks']) or '(none)'}")
    if "referenced" in row:
        lines.append(f"referenced: {', '.join(row['referenced']) or '(none)'}")
    if "events" in row:
        events = row["events"]
        if events:
            lines.append("events:")
            lines.extend(f"  {_format_event_line(event)}" for event in events)
        else:
            lines.append("events: (none)")
    return "\n".join(lines)


def task_plain_text_row(task: dict[str, Any]) -> dict[str, Any]:
    """`task` as plain-text views print it (`task-lifecycle` spec): a stored-`open` task with open
    blockers shows `blocked*`, and `blocked_by` is comma-joined. JSON never goes
    through this, so it keeps the stored state.
    """
    shown = dict(task)
    if task.get("state") == "open" and task.get("blocked_by"):
        shown["state"] = "blocked*"
    if "blocked_by" in task:
        shown["blocked_by"] = ",".join(task["blocked_by"])
    return shown


def _same_row(row: dict[str, Any]) -> dict[str, Any]:
    return row


def _emit(
    rows: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None,
    default_fields: Sequence[str],
    wide_fields: Sequence[str],
    plain_text_row: Callable[[dict[str, Any]], dict[str, Any]] = _same_row,
) -> None:
    if output == "json":
        click.echo(json.dumps([filter_fields(row, fields) for row in rows]))
        return
    table = _table(
        rows,
        output=output,
        fields=fields,
        default_fields=default_fields,
        wide_fields=wide_fields,
        plain_text_row=plain_text_row,
    )
    if table:
        click.echo(table)


def _table(
    rows: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None,
    default_fields: Sequence[str],
    wide_fields: Sequence[str],
    plain_text_row: Callable[[dict[str, Any]], dict[str, Any]] = _same_row,
) -> str:
    projected = [filter_fields(plain_text_row(row), fields) for row in rows]
    columns = wide_fields if output == "wide" else default_fields
    return render_table(projected, fields, default_fields=columns)


def emit_tasks(
    tasks: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None = None,
) -> None:
    """Print `tasks` as a JSON array or a table — the one place that owns this shape."""
    _emit(
        tasks,
        output=output,
        fields=fields,
        default_fields=LIST_TABLE_DEFAULT_FIELDS,
        wide_fields=LIST_TABLE_WIDE_FIELDS,
        plain_text_row=task_plain_text_row,
    )


def emit_facts(
    facts: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None = None,
) -> None:
    """Print `facts` as a JSON array or a table — the fact-group equivalent of emit_tasks.

    The default table cuts a long claim; `-o wide` and an explicit `fields` keep it whole.
    """
    _emit(
        _cut_long_claims(facts, output=output, fields=fields),
        output=output,
        fields=fields,
        default_fields=FACT_LIST_TABLE_DEFAULT_FIELDS,
        wide_fields=FACT_LIST_TABLE_WIDE_FIELDS,
    )


def emit_events(events: Sequence[dict[str, Any]], *, output: OutputFormat) -> None:
    """Print `log`'s event rows as a JSON array or one line per event, each led
    by the record's ref -- the event equivalent of `emit_tasks`.
    """
    if output == "json":
        click.echo(json.dumps(list(events)))
        return
    for event in events:
        click.echo(_format_event_line(event, ref=event["ref"]))


def fact_table(facts: Sequence[dict[str, Any]], *, output: OutputFormat) -> str:
    """`facts` as the same table `fact list` prints (`table` or `wide`), as a
    string for a caller that embeds it, such as `brief`.
    """
    return _table(
        _cut_long_claims(facts, output=output, fields=None),
        output=output,
        fields=None,
        default_fields=FACT_LIST_TABLE_DEFAULT_FIELDS,
        wide_fields=FACT_LIST_TABLE_WIDE_FIELDS,
    )


def _cut_long_claims(
    facts: Sequence[dict[str, Any]], *, output: OutputFormat, fields: Sequence[str] | None
) -> Sequence[dict[str, Any]]:
    if output != "table" or fields is not None:
        return facts
    return [
        {**fact, "claim": _truncate_display(fact["claim"], FACT_CLAIM_TABLE_WIDTH)}
        for fact in facts
    ]


def _emit_with_detail(
    rows: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None,
    default_fields: Sequence[str],
    block_field: str,
    plain_text_row: Callable[[dict[str, Any]], dict[str, Any]] = _same_row,
) -> None:
    if output == "json":
        click.echo(json.dumps([filter_fields(row, fields) for row in rows]))
        return
    projected = [filter_fields(plain_text_row(row), fields) for row in rows]
    columns = list(fields) if fields is not None else list(default_fields)
    for index, row in enumerate(projected):
        if index:
            click.echo()
        click.echo(render_detail_header(row, columns, block_field=block_field))
        detail = render_detail_sections(rows[index])
        if detail:
            click.echo()
            click.echo(detail)


def emit_task_detail(
    tasks: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None = None,
) -> None:
    """`emit_tasks`, but plain-text output also includes labels/links/subtasks/events
    -- for `task show`, where those keys are always present on each row.
    """
    _emit_with_detail(
        tasks,
        output=output,
        fields=fields,
        default_fields=LIST_FIELDS,
        block_field="description",
        plain_text_row=task_plain_text_row,
    )


def emit_fact_detail(
    facts: Sequence[dict[str, Any]],
    *,
    output: OutputFormat,
    fields: Sequence[str] | None = None,
) -> None:
    """`emit_facts`, but plain-text output also includes the event history --
    for `fact show`, where the events key is always present on each row.
    """
    _emit_with_detail(
        facts, output=output, fields=fields, default_fields=FACT_LIST_FIELDS, block_field="proof"
    )


def emit_error(error: CorveeError) -> None:
    """Failure always writes a JSON object to stderr, regardless of -o/--output."""
    click.echo(json.dumps(error.to_json()), err=True)
