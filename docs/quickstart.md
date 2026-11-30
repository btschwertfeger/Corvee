# Quickstart

## Install

```bash
uv tool install corvee
```

## Set up a project

Run once per project, from the project root:

```bash
corvee init
```

This creates `.corvee/config.toml` (analogous to `.git`) and, if the project
already has a `.gitignore`, adds `.corvee/` to it. It also prints two short pointer blocks: one to paste into
this project's own `AGENTS.md`, and one worded for a global agents config
such as `~/.claude/CLAUDE.md`, to apply across every project instead. The
task database itself (`.corvee/corvee.db`) is never committed. It is local,
per-machine state, the same way `.git/` on its own is not the thing you
push.

## Identify yourself

Two values identify the caller: a stable actor, unchanged across sessions,
and an optional per-session token. Set them with global flags, before the
subcommand:

```bash
corvee --actor agent:claude --session-id session-42 task list -o json
```

or with environment variables, which the flags override when both are
present:

```bash
export CORVEE_ACTOR=agent:claude
export CORVEE_SESSION_ID=session-42
```

The flags exist for agent harnesses with a permission allowlist that
matches on the literal command text (e.g. anything starting with `corvee`):
`CORVEE_ACTOR=... corvee task list` or `export CORVEE_ACTOR=... && corvee
task list` doesn't start with `corvee`, so a `corvee ...` allowlist rule
never matches it, forcing manual approval on every call. The flag form
does start with `corvee`, so it does.

If neither is set, the actor defaults to `human:$USER`, so interactive
shell use needs no setup.

## Start every Claude Code session with the brief

A `SessionStart` hook can run `corvee brief` for the agent, so it sees its
claimed tasks, what is ready, and recent facts without remembering to ask.
It can also give the session its own identity. Save this as
`.claude/hooks/corvee-session-start.sh` and make it executable (it needs
`jq`):

```bash
#!/bin/bash
session_id=$(jq --raw-output .session_id)
{
  echo "export CORVEE_ACTOR=agent:claude"
  echo "export CORVEE_SESSION_ID=$session_id"
} >> "$CLAUDE_ENV_FILE"
corvee --actor agent:claude --session-id "$session_id" brief -o json
```

Then register it in `.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/corvee-session-start.sh"
          }
        ]
      }
    ]
  }
}
```

Claude Code reads the session id from the hook's stdin and adds the
script's stdout to the session's context. Without a `matcher` the hook runs
on startup, resume, `/clear`, and compaction, so the agent re-orients after
each. Lines written to `CLAUDE_ENV_FILE` become environment variables for
every later Bash command in the session, so a plain `corvee task claim
TASK-14` carries `agent:claude` and that session's id, and still matches a
`corvee ...` allowlist rule. The hook's own `corvee` call passes the flags
because those variables apply to later Bash commands, not to the hook
itself. Claude Code truncates hook
output beyond 10,000 characters (see its [hooks
reference](https://code.claude.com/docs/en/hooks)).

## The core loop

```bash
corvee task mine -o json                             # what am I already working on?
corvee task ready -o json                            # what could I start right now?
corvee task search "auth token" -o json              # does a task for this exist already?
corvee task add "Fix the flaky auth test" --description "..." -o json  # file one if not
corvee task claim TASK-14 -o json                    # reserve it, state stays open
corvee task start TASK-14 -o json                    # begin work, moves it to in_progress
corvee task comment TASK-14 "found the root cause" -o json
corvee task update TASK-14 --state done -o json      # finish it, claim clears automatically
```

Most commands accept `-o`/`--output` and, with `json`, print a JSON array
of objects to stdout. A handful of exceptions are covered in
[Commands](commands.md). On failure, nothing is written to stdout and a
JSON error object goes to stderr instead, so a caller can parse stdout
unconditionally.

## Catching up on what changed

After a break, `corvee log` lists every task and fact event from both
databases, newest first, so you see what other actors did without opening
each record. `--since` takes a duration such as `1d`, and `--by`, `--kind`,
and `--limit` narrow the feed further. See the [activity log
spec](https://github.com/btschwertfeger/Corvee/blob/master/openspec/specs/activity-log/spec.md)
for the exact rules.

```
$ corvee log --limit 3
2026-09-15T06:28:27.892Z  FACT-1  agent:claude  verified  proof: pip show requests | grep License
2026-09-15T06:28:27.892Z  FACT-1  agent:claude  created  requests is Apache-2.0 licensed
2026-09-15T06:28:27.810Z  TASK-1  agent:claude  field_change  claimed_by: agent:claude -> None
```

## What the output looks like

With `-o table` (the default), mutating commands print a fixed-width table
of just enough to identify and triage the affected row(s):

```
$ corvee task add "Fix the flaky auth test" --description "Retry logic in test_auth.py::test_login_retry is racy under load"
ID      TITLE                    TYPE  PRIORITY  STATE  SCOPE
TASK-1  Fix the flaky auth test  task  medium    open   local
```

`-o wide` restores the columns the default drops, on the row-listing
commands (`task list`/`ready`/`search`/`mine`, `fact list`/`search`,
`brief`):

```
$ corvee task list -o wide
ID      TITLE                    TYPE  PRIORITY  STATE  CLAIMED_BY  CLAIMED_AT  ASSIGNED_TO  CREATED_AT                UPDATED_AT                SCOPE  BLOCKED_BY
TASK-1  Fix the flaky auth test  task  medium    open                                        2026-09-15T06:28:27.641Z  2026-09-15T06:28:27.641Z  local
```

A task that has an unfinished blocker (`corvee task link A B --relation
blocks`) shows `blocked*` in the `STATE` column while its stored state is
still `open`, and goes back to `open` when the last blocker is done or
cancelled. A plain `blocked` was set by hand with `task update --state
blocked`. `-o json` keeps the stored `state` and adds a `blocked_by` array
with the open blockers' ids instead.

`task show` prints the full record instead, including every claim, state
change, and comment against it, in order, under `events:`. This is the
audit trail a later session (or a different agent entirely) reads instead
of re-deriving what happened:

```
$ corvee task show TASK-1
id: TASK-1
title: Fix the flaky auth test
type: task
priority: medium
state: done
claimed_by: (none)
claimed_at: (none)
assigned_to: (none)
created_at: 2026-09-15T06:28:27.641Z
updated_at: 2026-09-15T06:28:27.810Z
scope: local
blocked_by:

description:
Retry logic in test_auth.py::test_login_retry is racy under load

labels: (none)
links: (none)
subtasks: (none)
referenced: (none)
events:
  2026-09-15T06:28:27.641Z  agent:claude  created  Fix the flaky auth test
  2026-09-15T06:28:27.683Z  agent:claude  field_change  claimed_by: None -> agent:claude
  2026-09-15T06:28:27.725Z  agent:claude  field_change  claimed_at: 2026-09-15T06:28:27.683Z -> 2026-09-15T06:28:27.725Z
  2026-09-15T06:28:27.725Z  agent:claude  field_change  state: open -> in_progress
  2026-09-15T06:28:27.768Z  agent:claude  comment  Root cause: the retry loop doesn't back off, so it hammers the endpoint before the rate limiter resets.
  2026-09-15T06:28:27.810Z  agent:claude  field_change  claimed_at: 2026-09-15T06:28:27.769Z -> 2026-09-15T06:28:27.810Z
  2026-09-15T06:28:27.810Z  agent:claude  field_change  state: in_progress -> done
  2026-09-15T06:28:27.810Z  agent:claude  field_change  claimed_by: agent:claude -> None
```

Facts follow the same two shapes. `fact add --proof` verifies immediately;
`fact show` carries the proof and its own `events:` trail:

```
$ corvee fact add "requests is Apache-2.0 licensed" --proof "pip show requests | grep License"
ID      CLAIM                            STATUS    SCOPE
FACT-1  requests is Apache-2.0 licensed  verified  local

$ corvee fact show FACT-1
id: FACT-1
claim: requests is Apache-2.0 licensed
status: verified
verified_at: 2026-09-15T06:28:27.892Z
verified_by: agent:claude
created_at: 2026-09-15T06:28:27.892Z
updated_at: 2026-09-15T06:28:27.892Z
scope: local

proof:
pip show requests | grep License

referenced: (none)
events:
  2026-09-15T06:28:27.892Z  agent:claude  created  requests is Apache-2.0 licensed
  2026-09-15T06:28:27.892Z  agent:claude  verified  proof: pip show requests | grep License
```

## Recording a checked-true fact

Separately from tasks, corvee holds a standalone store of checked-true
claims (a place to record something as verified, with proof and a date), so
an agent can retrieve it later instead of re-deriving or hallucinating it:

```bash
corvee fact search "license" -o json    # does a fact for this exist already?
corvee fact add "requests is Apache-2.0 licensed" -o json --proof \
  "pip download requests --no-deps -d /tmp && unzip -q /tmp/requests-*.whl -d /tmp/requests-whl \
  && grep -i '^License:' /tmp/requests-whl/*/METADATA"
corvee fact verify FACT-1 -o json --proof \
  "pip download requests --no-deps -d /tmp && unzip -q /tmp/requests-*.whl -d /tmp/requests-whl \
  && grep -i '^License:' /tmp/requests-whl/*/METADATA"   # re-verify later
```

Facts are not linked to tasks by the schema. Mention a fact's id in a task
comment if you want to connect the two.

## Tasks and facts that aren't project-specific

`--global` files a task or fact into one database shared across every
project on the machine (`~/.corvee/corvee.db`), created on first use, with
no extra setup:

```bash
corvee task add "renew the CA cert" --description "expires yearly" --global -o json
corvee task list -o json                    # merges local and global by default
corvee task list --scope local -o json      # this project's backlog only
```

Every id-based command (`claim`, `show`, `update`, ...) works on a global
id exactly the same as a local one. `TASK-GLOBAL-<n>`/`FACT-GLOBAL-<n>`
in the response tells you which database it came from, so `--global` is
only ever needed on `add`.

## Learn the rest

```bash
corvee explain          # a short cheat sheet, no DB access needed
corvee <command> --help # full flag reference with runnable examples
```

## Shell completion

```bash
eval "$(corvee completion bash)"   # or zsh / fish; add to your shell's rc file to keep it
```

Completes subcommands, flags, `--state`/`--priority`/`--type` choices, and
`TASK-<n>`/`FACT-<n>` arguments against real ids in the current project.
