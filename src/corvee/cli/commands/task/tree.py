#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import json
import sqlite3
from typing import Any

import click

from corvee.cli.completion import complete_labels, complete_task_ids
from corvee.cli.context import corvee_context
from corvee.cli.params import output_option
from corvee.constants import (
    PRIORITIES,
    STATES,
    TASK_TYPES,
    Scope,
    narrow_output_format,
    narrow_priority,
    narrow_state,
    narrow_task_type,
)
from corvee.db.links import get_children
from corvee.db.tasks import TaskFilter, list_tasks, require_task
from corvee.guards.labels import normalize_label
from corvee.models import parse_task_ref, task_ref

EPILOG = """\
\b
Examples:
See everything under an epic, several levels deep:
  corvee task tree TASK-1
Get the same tree as nested JSON:
  corvee task tree TASK-1 -o json
Pull out every id in the subtree with jq:
  corvee task tree TASK-1 -o json | jq -r '.. | .id? // empty'
Hide finished work, keeping the parents that lead to open tasks:
  corvee task tree TASK-1 --state open
Show only the high-priority bugs carrying a label:
  corvee task tree TASK-1 --type bug --priority high --label api
"""


def _build_tree(
    conn: sqlite3.Connection, root_id: int, scope: Scope, filt: TaskFilter
) -> dict[str, Any]:
    """Nested {id, state, title, children} for the `parent_of` subtree at `root_id`.

    Keeps the root, every task matching `filt`, and every ancestor of a match.

    Iterative in both passes — walking the graph and rendering the result —
    a hand-edited cycle stops at the first already-visited id (the visited
    set is seeded with `root_id`) instead of hanging, and a plain long chain
    can't blow a recursion limit either, the same reasoning
    `guards/ancestry.py:is_reachable` and the fixed `cascade_cancel_descendants`
    already apply to graph walks over this data.
    """
    visited = {root_id}
    children_of: dict[int, list[int]] = {}
    discovery_order = [root_id]
    stack = [root_id]
    while stack:
        current = stack.pop()
        kids = [child for child in get_children(conn, current) if child not in visited]
        visited.update(kids)
        children_of[current] = kids
        discovery_order.extend(kids)
        stack.extend(kids)

    matching = {task.id for task in list_tasks(conn, filt, scope=scope)}
    nodes: dict[int, dict[str, Any]] = {}
    for task_id in reversed(discovery_order):
        children = [nodes[child_id] for child_id in children_of[task_id] if child_id in nodes]
        if task_id != root_id and task_id not in matching and not children:
            continue
        task = require_task(conn, task_id, scope=scope)
        nodes[task_id] = {
            "id": task_ref(task_id, scope),
            "state": task.state,
            "title": task.title,
            "children": children,
        }
    return nodes[root_id]


def _render_lines(root: dict[str, Any]) -> list[str]:
    lines = []
    stack: list[tuple[dict[str, Any], int]] = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        lines.append(f"{'  ' * depth}{node['id']} [{node['state']}] {node['title']}")
        for child in reversed(node["children"]):
            stack.append((child, depth + 1))
    return lines


@click.command(name="tree", epilog=EPILOG)
@click.argument("ref", shell_complete=complete_task_ids)
@click.option("--state", "-S", type=click.Choice(STATES))
@click.option("--type", "-t", "type_", type=click.Choice(TASK_TYPES))
@click.option("--priority", "-p", type=click.Choice(PRIORITIES))
@click.option("--label", "-l", "labels", multiple=True, shell_complete=complete_labels)
@output_option()
def tree(
    ref: str,
    state: str | None,
    type_: str | None,
    priority: str | None,
    labels: tuple[str, ...],
    output_format: str,
) -> None:
    """The full parent_of subtree rooted at <id>, as a tree instead of a flat list."""
    parsed = parse_task_ref(ref)
    filt = TaskFilter(
        states=(narrow_state(state),) if state else None,
        include_all=True,
        type=narrow_task_type(type_) if type_ else None,
        priority=narrow_priority(priority) if priority else None,
        labels=tuple(normalize_label(name) for name in labels),
    )
    with corvee_context(write=False, scope=parsed.scope) as ctx:
        result = _build_tree(ctx.conn, parsed.id, parsed.scope, filt)
    if narrow_output_format(output_format) == "json":
        click.echo(json.dumps(result))
    else:
        click.echo("\n".join(_render_lines(result)))
