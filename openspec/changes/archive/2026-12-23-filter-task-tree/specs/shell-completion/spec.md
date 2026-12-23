# Spec Delta

## MODIFIED Requirements

### Requirement: Label options complete against local labels
Label-valued options (`--label` on `task add`, `task list`, `task ready`, and `task tree`, and `--add` and `--remove` on `task label`) SHALL complete against the local project's real label names, never merged across scope.

A mistyped label otherwise matches nothing without an error.

#### Scenario: Completing a label
- **WHEN** the local project has a label `api` and the shell completes `corvee task list --label a`
- **THEN** `api` is offered
