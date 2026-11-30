#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

"""Parameter shapes and helpers shared by `tools_write.py`, `tools_fact.py`,
and `tools_read.py`, split out so none of the three has to import from
either of the other two just to reuse a `Field` annotation or a context
helper.
"""

from pathlib import Path
from typing import Annotated, Any

from pydantic import Field

from corvee.cli.context import corvee_context
from corvee.constants import EVENT_KINDS, SCOPE_FILTERS, EventKind, Scope, ScopeFilter
from corvee.errors import UsageError
from corvee.mcp.scope import require_scope_available
from corvee.mcp.server_config import ServerConfig
from corvee.models import parse_fact_ref, parse_task_ref, parse_task_refs


def _enum_field(description: str, choices: tuple[str, ...]) -> Any:
    """A `str` `Field` whose JSON schema also advertises a closed set of
    valid values (`enum`), without pydantic enforcing it at the argument-
    parsing boundary the way a `Literal` type would. A bad value still
    reaches the tool's own handler and its existing `UsageError` (spec
    the `mcp-results-and-errors` spec's clean-error contract), rather than surfacing as a raw
    protocol-level validation error the SDK raises before the handler
    ever runs. The `enum` is purely advisory: a well-behaved host can
    validate against it before a round trip.
    """
    return Field(description=description, json_schema_extra={"enum": list(choices)})


# Parameter shapes repeated across several tools, defined once so every tool
# using them stays in sync (DRY) rather than re-typing the same description.
TaskRefArg = Annotated[
    str | int, Field(description="Task id: TASK-<n>, TASK-GLOBAL-<n>, or a bare integer.")
]
TaskRefsArg = Annotated[
    list[str | int],
    Field(
        description="One or more task ids (TASK-<n>, TASK-GLOBAL-<n>, or a "
        "bare integer), all sharing one scope, applied in one transaction."
    ),
]
FactRefArg = Annotated[
    str | int, Field(description="Fact id: FACT-<n>, FACT-GLOBAL-<n>, or a bare integer.")
]
SessionIdArg = Annotated[
    str | None,
    Field(
        description="Per-conversation session token; defaults to the "
        "server's own session id if omitted."
    ),
]
IsGlobalArg = Annotated[
    bool,
    Field(description="File into the shared global database instead of the local project."),
]
LimitArg = Annotated[
    int | float,
    Field(
        description="Maximum results, applied to the merged, sorted result "
        "across every scope searched (default 20)."
    ),
]


def scope_filter_field(description: str) -> Any:
    return _enum_field(description, SCOPE_FILTERS)


def event_kind_field(description: str) -> Any:
    return _enum_field(description, EVENT_KINDS)


def validate_limit(limit: int | float) -> int:
    """Narrow a `LimitArg` value to a positive int, the way `validate_scope_filter`
    narrows a scope string -- a bad value still reaches the tool's own
    `UsageError`, rather than surfacing as a raw protocol-level validation
    error the SDK raises before the handler ever runs (`float` is only in
    `LimitArg`'s type because pydantic already coerces a whole-number float
    to `int` for a plain `int` field; only a fractional one like `1.5`
    reaches here).
    """
    if isinstance(limit, float) and not limit.is_integer():
        raise UsageError("invalid_limit", f"limit must be a whole number, got {limit}")
    limit = int(limit)
    if limit < 1:
        raise UsageError("invalid_limit", f"limit must be >= 1, got {limit}")
    return limit


def project_db_path(config: ServerConfig) -> Path | None:
    """The resolved project's already-known db path, used verbatim by
    `corvee_context(project_db_path=...)` instead of `project_root=...`
    so a tool call never re-walks the filesystem to `.corvee/config.toml`
    and re-parses it -- `config.project` is already a fully-resolved
    `ProjectConfig` (TASK-37).
    """
    return config.project.db_path if config.project else None


def session_id_for(config: ServerConfig, session_id: str | None) -> str:
    """A write tool's own `session_id` argument, if given, else the
    server's default (`mcp-process-model` spec) -- never `None`, unlike the CLI's own
    optional `--session-id`. Falling all the way through to `None` here
    would make the argument's own default indistinguishable from a caller
    that genuinely wants no session id, and would defeat the server
    default `resolve_server_session_id` exists to provide.
    """
    return session_id or config.session_id


def validate_scope_filter(scope: str) -> ScopeFilter:
    if scope not in SCOPE_FILTERS:
        raise UsageError(
            "invalid_scope", f"invalid scope {scope!r}: expected one of {SCOPE_FILTERS}"
        )
    return scope


def validate_event_kind(kind: str) -> EventKind:
    if kind not in EVENT_KINDS:
        raise UsageError("invalid_kind", f"invalid kind {kind!r}: expected one of {EVENT_KINDS}")
    return kind


def _scoped_write_context(config: ServerConfig, scope: Scope) -> Any:
    """Check `scope` is available on this server and return an un-entered
    `corvee_context(write=True, ...)` for it -- the part `write_context`,
    `write_context_batch`, and `fact_write_context` all do identically,
    the only difference between them being how they arrive at `scope`.
    """
    require_scope_available(config, scope)
    db_path = project_db_path(config) if scope == "local" else None
    return corvee_context(write=True, scope=scope, actor=config.actor, project_db_path=db_path)


def write_context(config: ServerConfig, ref: str | int) -> tuple[Any, Any]:
    """Parse `ref`, check its scope is available on this server, and return
    (parsed_ref, an un-entered corvee_context(write=True, ...)) for the
    caller to `with`. Kept separate from entering the context so a tool
    that needs to run more than one write against the same transaction
    (`task_block`) can still do so under one `with` block.
    """
    parsed = parse_task_ref(str(ref))
    return parsed, _scoped_write_context(config, parsed.scope)


def fact_write_context(config: ServerConfig, ref: str | int) -> tuple[Any, Any]:
    """The fact-side counterpart to `write_context`. Parses a fact `ref`,
    checks its scope is available on this server, and returns (parsed_ref,
    an un-entered corvee_context(write=True, ...)) for the caller to `with`.
    """
    parsed = parse_fact_ref(str(ref))
    return parsed, _scoped_write_context(config, parsed.scope)


def write_context_batch(
    config: ServerConfig, refs: list[str | int]
) -> tuple[list[int], Scope, Any]:
    """The batch counterpart to `write_context`, for a tool mirroring a CLI
    command that itself takes several `task_refs` in one transaction
    (`task_update`, `task_label`, `task_unlabel`, `task_assign`,
    `task_unassign`). Parses every ref with the same `parse_task_refs` the
    CLI command already calls, requiring they all share one scope, then
    returns (task_ids, scope, an un-entered corvee_context(write=True,
    ...)) for the caller to `with`.
    """
    task_ids, scope = parse_task_refs([str(ref) for ref in refs])
    return task_ids, scope, _scoped_write_context(config, scope)
