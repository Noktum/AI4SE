## 1. Implement impact analysis

- [x] 1.1 Add Git snapshot reading for a package path and revision validation.
- [x] 1.2 Extend index building for in-memory snapshots and record definition spans including decorators.
- [x] 1.3 Map diff lines to added/modified definitions, including duplicates, new files and module-level changes.
- [x] 1.4 Traverse `HEAD` callers to depth 1 and 2 and produce deterministic JSON.

## 2. Implement CLI and HTML report

- [x] 2.1 Add the `impact` subcommand with `--base`, `--head`, `--html` and exit-code mapping.
- [x] 2.2 Implement snippet selection from Git blobs and the JSON schema.
- [x] 2.3 Implement the offline interactive HTML report with statuses, depth switches and node details.

## 3. Verify and document

- [x] 3.1 Add tests for changed definitions, callers, duplicates, empty diffs, errors and HTML content.
- [x] 3.2 Run lab 1 tests, impact checks and FastAPI part 1 check.
- [x] 3.3 Document the command and update README/OpenSpec archives.
