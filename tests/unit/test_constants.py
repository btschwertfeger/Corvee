#
# Copyright (C) 2026 Benjamin Thomas Schwertfeger
# SPDX-License-Identifier: Apache-2.0
# https://github.com/btschwertfeger
#

from collections.abc import Callable

import pytest

from corvee.constants import (
    EVENT_KINDS,
    FACT_LIST_FIELDS,
    FACT_LIST_TABLE_DEFAULT_FIELDS,
    FACT_LIST_TABLE_WIDE_FIELDS,
    FACT_STATUSES,
    LABEL_PATTERN,
    LIST_FIELDS,
    LIST_TABLE_DEFAULT_FIELDS,
    LIST_TABLE_WIDE_FIELDS,
    OPEN_STATES,
    OUTPUT_FORMATS,
    PRIORITIES,
    RELATIONS,
    SCOPE_FILTERS,
    SCOPES,
    STATES,
    TASK_TYPES,
    TRANSITIONS,
    narrow_event_kind,
    narrow_fact_status,
    narrow_output_format,
    narrow_priority,
    narrow_relation,
    narrow_scope,
    narrow_scope_filter,
    narrow_state,
    narrow_task_type,
)


class TestValueSets:
    def test_states_cover_all_documented_values(self) -> None:
        """STATES matches the exact set/order the spec documents for task state."""
        assert STATES == ("open", "in_progress", "blocked", "review", "done", "cancelled")

    def test_priorities_cover_all_documented_values(self) -> None:
        """PRIORITIES matches the exact set/order the spec documents for priority."""
        assert PRIORITIES == ("low", "medium", "high", "critical")

    def test_task_types_cover_all_documented_values(self) -> None:
        """TASK_TYPES matches the exact set the spec documents for task type."""
        assert TASK_TYPES == ("task", "bug", "feature", "epic", "chore", "spike")

    def test_relations_cover_all_documented_values(self) -> None:
        """RELATIONS matches the exact set the spec documents for task links."""
        assert RELATIONS == ("blocks", "relates_to", "duplicates", "parent_of")

    def test_fact_statuses_cover_all_documented_values(self) -> None:
        """FACT_STATUSES matches the exact set the spec documents for fact status."""
        assert FACT_STATUSES == ("unverified", "verified", "retracted")

    def test_output_formats_cover_all_documented_values(self) -> None:
        """OUTPUT_FORMATS matches the exact set the spec documents for -o/--output."""
        assert OUTPUT_FORMATS == ("table", "wide", "json")

    def test_event_kinds_cover_every_task_and_fact_event_kind(self) -> None:
        """EVENT_KINDS matches the exact set the spec documents for `log --kind`."""
        assert EVENT_KINDS == (
            "created",
            "comment",
            "field_change",
            "revised",
            "verified",
            "unverified",
            "retracted",
        )

    def test_open_states_excludes_done_and_cancelled(self) -> None:
        """OPEN_STATES excludes exactly the two terminal states, matching the "open" filter rule."""
        assert frozenset(STATES) - {"done", "cancelled"} == OPEN_STATES
        assert "done" not in OPEN_STATES
        assert "cancelled" not in OPEN_STATES

    def test_list_fields_is_the_documented_flat_column_allowlist(self) -> None:
        """LIST_FIELDS matches the exact --fields allow-list the spec documents for tasks."""
        assert LIST_FIELDS == (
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

    def test_fact_list_fields_is_the_documented_flat_column_allowlist(self) -> None:
        """FACT_LIST_FIELDS matches the exact --fields allow-list the spec documents for facts."""
        assert FACT_LIST_FIELDS == (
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

    def test_list_table_default_fields_is_the_minimal_triage_set(self) -> None:
        """`-o table` (the default) shows only enough to identify and triage a row,
        excluding "scope" -- already encoded in the id itself.
        """
        assert LIST_TABLE_DEFAULT_FIELDS == ("id", "title", "type", "priority", "state")

    def test_list_table_wide_fields_is_list_fields_minus_description(self) -> None:
        """`-o wide` is LIST_FIELDS with the long free-text description column
        dropped, in the same order.
        """
        assert tuple(f for f in LIST_FIELDS if f != "description") == LIST_TABLE_WIDE_FIELDS

    def test_fact_list_table_default_fields_is_the_minimal_triage_set(self) -> None:
        """`-o table` (the default) shows only enough to identify and triage a fact,
        excluding "scope" -- already encoded in the id itself.
        """
        assert FACT_LIST_TABLE_DEFAULT_FIELDS == ("id", "claim", "status")

    def test_fact_list_table_wide_fields_is_fact_list_fields_minus_proof(self) -> None:
        """`-o wide` is FACT_LIST_FIELDS with the long free-text proof column
        dropped, in the same order.
        """
        assert tuple(f for f in FACT_LIST_FIELDS if f != "proof") == FACT_LIST_TABLE_WIDE_FIELDS


class TestNarrowers:
    """Each narrow_* function stands in for `typing.cast(Literal, value)`
    everywhere a value's real type is narrower than `str`: it returns the
    value unchanged for a member of its tuple, and raises for anything else
    instead of a cast's silent, unchecked trust.
    """

    @pytest.mark.parametrize(
        ("narrow", "choices"),
        [
            (narrow_state, STATES),
            (narrow_priority, PRIORITIES),
            (narrow_task_type, TASK_TYPES),
            (narrow_relation, RELATIONS),
            (narrow_fact_status, FACT_STATUSES),
            (narrow_scope, SCOPES),
            (narrow_scope_filter, SCOPE_FILTERS),
            (narrow_output_format, OUTPUT_FORMATS),
            (narrow_event_kind, EVENT_KINDS),
        ],
    )
    def test_returns_every_valid_value_unchanged(
        self, narrow: Callable[[str], str], choices: tuple[str, ...]
    ) -> None:
        for choice in choices:
            assert narrow(choice) == choice

    @pytest.mark.parametrize(
        "narrow",
        [
            narrow_state,
            narrow_priority,
            narrow_task_type,
            narrow_relation,
            narrow_fact_status,
            narrow_scope,
            narrow_scope_filter,
            narrow_output_format,
            narrow_event_kind,
        ],
    )
    def test_raises_for_a_value_outside_its_tuple(self, narrow: Callable[[str], str]) -> None:
        with pytest.raises(AssertionError):
            narrow("not-a-real-value")


class TestTransitions:
    def test_matches_documented_table(self) -> None:
        """TRANSITIONS matches the exact state machine the spec's transition table documents."""
        assert {
            "open": frozenset({"in_progress", "blocked", "done", "cancelled"}),
            "in_progress": frozenset({"open", "blocked", "review", "done", "cancelled"}),
            "blocked": frozenset({"open", "in_progress", "cancelled"}),
            "review": frozenset({"in_progress", "blocked", "done", "cancelled"}),
            "done": frozenset({"open", "in_progress"}),
            "cancelled": frozenset({"open"}),
        } == TRANSITIONS

    def test_has_an_entry_for_every_state(self) -> None:
        """Every state has a (possibly empty) transitions entry, so a lookup never KeyErrors."""
        assert set(TRANSITIONS.keys()) == set(STATES)


class TestLabelPattern:
    def test_accepts_documented_examples(self) -> None:
        """LABEL_PATTERN accepts the lowercase/dotted/slashed forms the spec allows."""
        assert LABEL_PATTERN.fullmatch("api")
        assert LABEL_PATTERN.fullmatch("api-urgent")
        assert LABEL_PATTERN.fullmatch("a.b_c/d-9")
        assert LABEL_PATTERN.fullmatch("a" * 50)

    def test_rejects_invalid_examples(self) -> None:
        """LABEL_PATTERN rejects empty, leading-punct, spaced, uppercase, or too-long names."""
        assert LABEL_PATTERN.fullmatch("") is None
        assert LABEL_PATTERN.fullmatch("-leading") is None
        assert LABEL_PATTERN.fullmatch("has space") is None
        assert LABEL_PATTERN.fullmatch("UPPER") is None
        assert LABEL_PATTERN.fullmatch("a" * 51) is None
