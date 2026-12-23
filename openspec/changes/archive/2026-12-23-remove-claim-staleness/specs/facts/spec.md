# Spec Delta

## MODIFIED Requirements

### Requirement: `fact list --stale` finds old verifications
`corvee fact list --stale [<duration>]` SHALL match facts where `verified_at` is not null and older than the cutoff, defaulting to `4h` and parsing the duration as `--since` does. Unverified and retracted facts SHALL never match.

#### Scenario: Old verification
- **WHEN** a fact was verified 40 days ago and `corvee fact list --stale 30d` runs
- **THEN** the fact is listed
