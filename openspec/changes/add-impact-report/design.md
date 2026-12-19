## Context

`repo-map` already indexes Python files with Tree-sitter and builds an approximate call graph. The new `impact` command must combine that graph with two Git snapshots, which may differ from the working tree and may not contain the package on disk.

## Goals / Non-Goals

**Goals:**
- Resolve the package path relative to the Git repository root and read all source from the selected commits.
- Map each changed line to the most deeply nested definition (including decorators) in the relevant snapshot.
- Build deterministic JSON nodes and edges for depth 0, 1 and 2.
- Render a local, offline HTML report with status labels, depth switching, node selection and code snippets.

**Non-Goals:**
- Type inference or richer call-graph analysis beyond the rules of lab 1.
- Server-side rendering, network assets, or persistence.
- Removing definitions in this part; removed definitions are added in the follow-up change.

## Decisions

- **Snapshot source abstraction.** A new module reads `.py` blobs from Git using `git ls-tree` and `git show`, skipping hidden directories and `__pycache__` like lab 1. `RepoIndex` gets an in-memory build path that preserves Git-root-relative file paths while keeping the existing filesystem builder for old commands.
- **Definition spans.** The index records each definition's start/end lines, including its decorators. A changed line maps to the deepest containing definition; top-level changes map to the module.
- **Diff parsing.** Use `git diff --unified=0 --no-color --no-ext-diff BASE HEAD -- PACKAGE_PATH` and parse the hunk line numbers. Added lines identify `added`/`modified` definitions in `HEAD`; removed files and definitions are deferred to part 2.2.
- **Callers.** Start from changed `HEAD` definitions and traverse reverse call-graph edges in `HEAD` to depths 1 and 2. A node is emitted once, at its minimum depth.
- **Deterministic IDs.** Node IDs are derived from stable node fields (revision, file, qualified name, kind, line, change) and sorted output lists; edges reference those IDs.
- **Snippets.** For an added/modified node, pick the first added line in its span if its definition is affected by additions; otherwise use the definition line. Read text directly from the selected Git blob, with no trailing newline.
- **HTML.** The generator embeds JSON data, CSS and JavaScript in one file. The page shows all report nodes with textual status labels, depth controls for 1/2, an edge/list view, and a details panel showing qualified name, file, definition line, revision, snippet and snippet line when different from the definition line.

## Risks / Trade-offs

- A file with syntax errors still parses through Tree-sitter; changed-line mapping may fall back to the module when no definition span matches.
- Git errors and invalid package paths must be separated carefully: missing revisions are exit code 1, while invalid root/package locations are exit code 2.

## Mockup

```text
+--------------------------------------------------------------+
| repo-map impact   BASE: 6ab68c6   HEAD: 08dad5c              |
| Depth: [1] [2]                      Changed: 2  Context: 2   |
+-----------------------------+--------------------------------+
| Nodes / graph               | Details                        |
|                             | fastapi.openapi.utils.         |
| [modified] get_openapi_path |   get_openapi_path             |
|      ^                      | file: fastapi/openapi/utils.py |
| [context] get_openapi       | line: 353   revision: HEAD     |
|      ^                      | snippet line 381               |
| [context] FastAPI.openapi   |   381: ...changed line...      |
+-----------------------------+--------------------------------+
```
