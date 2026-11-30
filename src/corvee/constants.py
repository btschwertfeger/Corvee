#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

import re
from typing import Literal, get_args

State = Literal["open", "in_progress", "blocked", "review", "done", "cancelled"]
Priority = Literal["low", "medium", "high", "critical"]
TaskType = Literal["task", "bug", "feature", "epic", "chore", "spike"]
Relation = Literal["blocks", "relates_to", "duplicates", "parent_of"]
FactStatus = Literal["unverified", "verified", "retracted"]
Scope = Literal["local", "global"]
ScopeFilter = Literal["local", "global", "all"]
OutputFormat = Literal["table", "wide", "json"]
EventKind = Literal[
    "created", "comment", "field_change", "revised", "verified", "unverified", "retracted"
]

STATES: tuple[State, ...] = get_args(State)
PRIORITIES: tuple[Priority, ...] = get_args(Priority)
TASK_TYPES: tuple[TaskType, ...] = get_args(TaskType)
RELATIONS: tuple[Relation, ...] = get_args(Relation)
FACT_STATUSES: tuple[FactStatus, ...] = get_args(FactStatus)
SCOPE_FILTERS: tuple[ScopeFilter, ...] = get_args(ScopeFilter)
SCOPES: tuple[Scope, ...] = get_args(Scope)
OUTPUT_FORMATS: tuple[OutputFormat, ...] = get_args(OutputFormat)
EVENT_KINDS: tuple[EventKind, ...] = get_args(EventKind)


# The seven functions below narrow an already-validated `str` to its
# Literal type, standing in for `typing.cast`, which only tells the type
# checker to trust the annotation and does nothing at runtime. Each is for
# a value some earlier boundary (a click.Choice(...) option or a JSON
# batch item already round-tripped through one of the other narrowers)
# already restricts to the tuple checked here, so raising is a
# should-never-happen backstop, not user-facing input validation. schema.py
# has no CHECK constraint behind it (`data-model` spec), so a hand-edited row
# reaches it unchecked. MCP tool arguments get their own `UsageError`-raising
# checks instead (`mcp/tools_common.py::validate_scope_filter`), since a
# caller there can send any string.


def narrow_state(value: str) -> State:
    if value not in STATES:
        raise AssertionError(f"unexpected state: {value!r}")
    return value


def narrow_priority(value: str) -> Priority:
    if value not in PRIORITIES:
        raise AssertionError(f"unexpected priority: {value!r}")
    return value


def narrow_task_type(value: str) -> TaskType:
    if value not in TASK_TYPES:
        raise AssertionError(f"unexpected task type: {value!r}")
    return value


def narrow_relation(value: str) -> Relation:
    if value not in RELATIONS:
        raise AssertionError(f"unexpected relation: {value!r}")
    return value


def narrow_fact_status(value: str) -> FactStatus:
    if value not in FACT_STATUSES:
        raise AssertionError(f"unexpected fact status: {value!r}")
    return value


def narrow_scope(value: str) -> Scope:
    if value not in SCOPES:
        raise AssertionError(f"unexpected scope: {value!r}")
    return value


def narrow_scope_filter(value: str) -> ScopeFilter:
    if value not in SCOPE_FILTERS:
        raise AssertionError(f"unexpected scope filter: {value!r}")
    return value


def narrow_output_format(value: str) -> OutputFormat:
    if value not in OUTPUT_FORMATS:
        raise AssertionError(f"unexpected output format: {value!r}")
    return value


def narrow_event_kind(value: str) -> EventKind:
    if value not in EVENT_KINDS:
        raise AssertionError(f"unexpected event kind: {value!r}")
    return value


DEFAULT_STATE: State = "open"
DEFAULT_PRIORITY: Priority = "medium"
DEFAULT_TASK_TYPE: TaskType = "task"
DEFAULT_FACT_STATUS: FactStatus = "unverified"

# Priority descending: first row of `corvee ready` is the most worth starting.
PRIORITY_ORDER: dict[Priority, int] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}

TERMINAL_STATES: frozenset[State] = frozenset({"done", "cancelled"})
OPEN_STATES: frozenset[State] = frozenset(STATES) - TERMINAL_STATES

# The permitted state transitions, as data rather than branching logic.
TRANSITIONS: dict[State, frozenset[State]] = {
    "open": frozenset({"in_progress", "blocked", "done", "cancelled"}),
    "in_progress": frozenset({"open", "blocked", "review", "done", "cancelled"}),
    "blocked": frozenset({"open", "in_progress", "cancelled"}),
    "review": frozenset({"in_progress", "blocked", "done", "cancelled"}),
    "done": frozenset({"open", "in_progress"}),
    "cancelled": frozenset({"open"}),
}

# Flat columns accepted by --fields on list/ready/search.
LIST_FIELDS: tuple[str, ...] = (
    "id",
    "title",
    "description",
    "type",
    "priority",
    "state",
    "claimed_by",
    "claimed_at",
    "assigned_to",
    "created_at",
    "updated_at",
    "scope",
    "blocked_by",
)

# Flat columns accepted by --fields on fact list/search.
FACT_LIST_FIELDS: tuple[str, ...] = (
    "id",
    "claim",
    "status",
    "verified_at",
    "verified_by",
    "proof",
    "created_at",
    "updated_at",
    "scope",
)

# Table columns shown when list/ready/search/mine (and every other table-
# rendering command) is run with `-o table` (the default) and no --fields:
# just enough to identify and triage a row. "scope" is left out: it's
# already encoded in the id itself (TASK-GLOBAL-<n> vs. the plain local
# form). `-o wide` shows LIST_TABLE_WIDE_FIELDS instead; --fields can
# request any LIST_FIELDS column, including "description" or "scope",
# regardless of `-o`. Does not affect `-o json`, which always returns the
# full row shape.
LIST_TABLE_DEFAULT_FIELDS: tuple[str, ...] = (
    "id",
    "title",
    "type",
    "priority",
    "state",
)

# `-o wide` on the same commands: LIST_FIELDS minus "description", the long
# free-text column that blows up a fixed-width table's row length even at
# this level -- --fields can still request it explicitly.
LIST_TABLE_WIDE_FIELDS: tuple[str, ...] = (
    "id",
    "title",
    "type",
    "priority",
    "state",
    "claimed_by",
    "claimed_at",
    "assigned_to",
    "created_at",
    "updated_at",
    "scope",
    "blocked_by",
)

# The fact-group equivalent of LIST_TABLE_DEFAULT_FIELDS, "scope" left out
# for the same reason.
FACT_LIST_TABLE_DEFAULT_FIELDS: tuple[str, ...] = (
    "id",
    "claim",
    "status",
)

# Terminal cells the default `-o table` fact output gives the claim column,
# ellipsis included; `-o wide` and an explicit --fields show it in full.
FACT_CLAIM_TABLE_WIDTH = 60

# The fact-group equivalent of LIST_TABLE_WIDE_FIELDS: FACT_LIST_FIELDS minus
# "proof".
FACT_LIST_TABLE_WIDE_FIELDS: tuple[str, ...] = (
    "id",
    "claim",
    "status",
    "verified_at",
    "verified_by",
    "created_at",
    "updated_at",
    "scope",
)

# Label names are lowercased/trimmed on the way in, [a-z0-9][a-z0-9._/-]{0,49}.
LABEL_PATTERN = re.compile(r"[a-z0-9][a-z0-9._/-]{0,49}")

DEFAULT_STALE_DURATION = "4h"
