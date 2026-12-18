#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import click

from corvee.cli.completion import complete_task_ids
from corvee.cli.context import corvee_context
from corvee.cli.params import output_option
from corvee.constants import narrow_output_format
from corvee.db.tasks import apply_update
from corvee.models import parse_task_refs
from corvee.output import emit_tasks

EPILOG = """\
\b
Examples:
Resume a task you paused back to open while still claimed:
  corvee task start TASK-14
Start it and get the result as JSON:
  corvee task start 14 -o json
Start a batch of tasks in one transaction:
  corvee task start 14 15 16 -o json
Take over a claim someone else is holding, then start it:
  corvee task start 14 --force
"""


@click.command(epilog=EPILOG)
@click.argument("task_refs", nargs=-1, required=True, shell_complete=complete_task_ids)
@click.option("--force", "-f", is_flag=True, help="Steal a claim held by another actor.")
@output_option(wide=True)
def start(task_refs: tuple[str, ...], force: bool, output_format: str) -> None:
    """Claim one or more tasks and move them to in_progress, in one transaction."""
    task_ids, scope = parse_task_refs(task_refs)
    with corvee_context(scope=scope) as ctx:
        results = [
            apply_update(
                ctx.conn,
                task_id,
                ctx.actor,
                session_id=ctx.session_id,
                state="in_progress",
                force=force,
                scope=scope,
            )[0]
            for task_id in task_ids
        ]
    emit_tasks([task.to_dict() for task in results], output=narrow_output_format(output_format))
