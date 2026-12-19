## 1. Extend impact analysis

- [ ] 1.1 Find removed definitions in the base snapshot, including deleted files and module nodes.
- [ ] 1.2 Look up callers of removed definitions in the base call graph.

## 2. Extend the report

- [ ] 2.1 Label removed nodes and BASE context nodes and show their stored locations.
- [ ] 2.2 Read each selected source snippet from the node's revision and show its revision commit hash.
- [ ] 2.3 Verify the current report scenarios, BASE graph/snippet scenarios and regression tests.

## 3. Verify part 2.1 behavior

- [ ] 3.1 Run the lab 2.1 checks and tests to confirm added/modified/context behavior is unchanged.
- [ ] 3.2 Run the removed-definition checks and all strict OpenSpec validation.
