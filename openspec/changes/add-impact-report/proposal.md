## Why

Reviewers need to move from a Git diff to the affected definitions and the call paths that reach them, without manually searching the repository.

## What Changes

- Add a `repo-map impact` command comparing two Git revisions (`--base` and `--head`) for a package under `--root`.
- Report added and modified definitions in `HEAD` together with their callers from the existing approximate call graph up to depth two.
- Produce deterministic JSON matching schema version 1, and an optional standalone interactive HTML report via `--html`.
- Keep the existing `repo-map` queries and their output unchanged.

## Capabilities

### New Capabilities

- `impact-report`: Compare two Git revisions, map changed lines to definitions, and expose the resulting call-impact report as JSON and HTML.

### Modified Capabilities

## Impact

- Adds a new CLI subcommand and report modules.
- Extends repository indexing so it can run against Git snapshots rather than only the working tree.
- Adds tests and documentation for the new command.
