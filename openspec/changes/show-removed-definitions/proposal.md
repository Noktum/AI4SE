## Why

Reviewers need to see removed definitions and the code that called them before a change.

## What Changes

- Add removed definitions to the impact map using the `BASE` snapshot and `BASE` call graph.
- Show the callers and source location from the snapshot revision when a reviewer selects a removed node.
- Show each node's source revision and full commit hash in the HTML report.
- Preserve the existing added/modified/context behavior from `impact-report`.

## Capabilities

### New Capabilities

- `removed-definitions`: Show removed definitions in the impact report.

### Modified Capabilities

- `impact-report`: Extend classification, snippet source and HTML details to cover removed definitions in `BASE`.

## Impact

Definition matching, impact traversal, JSON output, snippets and the HTML report.
