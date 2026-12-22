# Spec Delta

## REMOVED Requirements

### Requirement: Claims and output conventions
**Reason**: Claim staleness is being removed entirely; the cheat sheet should no longer mention a 4h stale window that doesn't exist. What remains of this requirement is no longer about claims specifically, just output conventions.
**Migration**: See the new "Output conventions" requirement below.

## ADDED Requirements

### Requirement: Output conventions
The block SHALL say that re-running `task claim` on a task already held refreshes it. It SHALL state that `-o json` is always passed and yields an array on stdout or an `{"error": {"code": ...}}` object on stderr, and SHALL point to `corvee <command> --help` for flags.

#### Scenario: Help pointer present
- **WHEN** `corvee explain` runs
- **THEN** the text points to `corvee <command> --help` for flags
