# Proposal

## Why

#89 shortened the `corvee explain` cheat sheet and added two paragraphs
without updating `explain-command`. The spec still requires text that
`explain` no longer prints, and says nothing about the added text.

## What Changes

Spec only. `corvee explain` keeps its current output.

- Drop the required `task start` example and resume explanation.
- Drop the required sentences on the `blocked*` table marker.
- Require the two shipped paragraphs: grouping under an epic, and the
  `stage/<name>` label convention.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `explain-command`: match the shipped cheat sheet.

## Impact

`openspec/specs/explain-command/spec.md`. No code, CLI, or test changes.
