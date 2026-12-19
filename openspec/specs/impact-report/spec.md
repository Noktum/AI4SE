# impact-report Specification

## Purpose
Provide a review map from a Git diff to changed definitions and their callers, as JSON and as a standalone HTML report.

## Requirements

### Requirement: Compare Git revisions

The command `repo-map impact --root ROOT --base BASE --head HEAD [--html FILE]` SHALL read the Python files under `ROOT` from the two Git revisions, not from the working tree. `BASE` and `HEAD` SHALL accept any Git revision and the JSON SHALL contain their full commit hashes.

#### Scenario: Package absent from the working tree

- **WHEN** the report is requested for a package path that exists in one commit but is absent from the checked-out revision
- **THEN** the command still builds the report from the Git snapshots and succeeds

#### Scenario: Empty diff

- **WHEN** `BASE` and `HEAD` resolve to the same commit or no lines under the package changed
- **THEN** the command exits successfully with `schema_version` 1 and empty `nodes` and `edges` arrays

### Requirement: Classify changed definitions

The report SHALL map changed lines to the most deeply nested definition containing them, including decorators. It SHALL emit `added` for definitions present only in `HEAD`, `removed` for definitions present only in `BASE`, `modified` for definitions present in both revisions and affected by diff lines, and `context` for callers. Added, modified and `HEAD` context nodes SHALL use revision `head`; removed and `BASE` context nodes SHALL use revision `base`. Changed and removed definitions SHALL have depth `0`. A new or deleted file SHALL produce a module node for its revision. A change outside any class or function SHALL produce a module node.

#### Scenario: Modified function and callers

- **WHEN** a function body changes and another function calls it directly and indirectly
- **THEN** the changed function is `modified` at depth 0, the direct caller is `context` at depth 1 and the indirect caller is `context` at depth 2, with edges from caller to callee

#### Scenario: Removed definition and caller

- **WHEN** a function is removed and another function called it in `BASE`
- **THEN** the removed function is `removed` at depth 0 with revision `base`, the `BASE` caller is `context` at depth 1, and an edge links the caller to the removed function

#### Scenario: Duplicate definitions in branches

- **WHEN** one of two same-named definitions in a file changes
- **THEN** only the changed definition is emitted as `modified` and its known caller links to it

#### Scenario: Snippet selection

- **WHEN** a modified or added definition has an added line in its span
- **THEN** its snippet is the first added line in that span from `HEAD`; otherwise its snippet is its definition line from the revision of the node. A removed node uses its definition line from `BASE`

### Requirement: JSON report shape

The JSON SHALL contain `schema_version`, `base`, `head`, `nodes` and `edges`. Every node SHALL contain `id`, `qualified_name`, `kind`, `change`, `revision`, `file` rooted at the Git repository, `line`, `depth` and `snippet` with `line` and `text`. Node IDs SHALL be unique and deterministic for the same revision pair. Edges SHALL connect nodes of the same revision from caller to callee.

#### Scenario: Repeated run is stable

- **WHEN** the command runs twice for the same commits and root
- **THEN** the emitted JSON objects are identical

### Requirement: Interactive HTML report

With `--html FILE`, the command SHALL write a standalone offline HTML report using the same data and still print the same JSON to stdout. The report SHALL label each node's status in text, provide depth switches for one and two steps, show full name, file, definition line, source revision with its full commit hash and code snippet on selection, and show the snippet line number when it differs from the definition line.

#### Scenario: Inspect changed node in browser

- **WHEN** the HTML report for a changed function is opened and the function is selected
- **THEN** its changed line is visible with the status label, its `head` revision commit hash, and depth switches can add depth-1 and depth-2 callers

#### Scenario: Inspect removed node in browser

- **WHEN** the HTML report for a removed function is opened and the function is selected
- **THEN** its `BASE` file, line, snippet and full `base` commit hash are visible

### Requirement: Impact command errors

Successful requests SHALL print one JSON object to stdout with empty stderr and exit code 0. Unknown revisions, Git read failures and HTML write failures SHALL leave stdout empty, write a message to stderr and exit with code 1. Invalid arguments, a root outside a Git repository, or a package path that is not a directory in either revision SHALL leave stdout empty, write an error/usage message to stderr and exit with code 2.

#### Scenario: Unknown revision

- **WHEN** `--head` names a missing revision
- **THEN** the command exits with code 1, empty stdout and a non-empty stderr message
