# removed-definitions Specification

## Purpose
Let a reviewer inspect removed definitions and verify where they were used before a change.

## Requirements

### Requirement: Report removed definitions

The impact report SHALL show definitions that exist only in the base snapshot as `removed`
nodes at depth 0 with revision `base`, and resolve their callers using the base snapshot call
graph. A deleted file SHALL produce a removed module node from the base snapshot. Snippets and
edges for removed nodes SHALL stay within the base snapshot.

#### Scenario: A removed helper had a caller

- **WHEN** a report compares the removal of `get_flat_dependant`
- **THEN** the report shows the removed node and finds its `BASE` caller `get_openapi_path` as a `context` node at depth 1, with an edge from the caller to the removed node

#### Scenario: Deleted file

- **WHEN** a file exists in `BASE` and is deleted in `HEAD`
- **THEN** its definitions and module node are reported as `removed` from `BASE`

### Requirement: Show source revisions

The impact report SHALL label the source revision and full commit hash for each node and read
its selected source snippet from the revision stored in that node. Removed nodes and `BASE`
context nodes SHALL load their snippet from `BASE`; added, modified and `HEAD` context nodes
SHALL load it from `HEAD`.

#### Scenario: Select a removed helper

- **WHEN** a reviewer selects the removed definition of `get_flat_dependant`
- **THEN** the report displays the stored `BASE` file and line, the fragment from `BASE`, and the `base` revision with its full commit hash
