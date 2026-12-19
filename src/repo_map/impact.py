"""Impact report: connect Git diffs with the call graph."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from repo_map.git_snapshot import (
    ImpactError,
    ImpactUsageError,
    diff_snapshots,
    ensure_package_in_revisions,
    read_snapshot,
    resolve_commit,
    resolve_repository,
)
from repo_map.index import RepoIndex, SymbolSpan
from repo_map.model import Symbol

__all__ = [
    "ImpactError",
    "ImpactUsageError",
    "build_impact_report",
    "write_html_report",
]


@dataclass(frozen=True)
class DefRef:
    revision: str
    key: tuple[str, str, str, int]  # file, qualified_name, kind, occurrence
    symbol: Symbol
    start_line: int
    end_line: int


@dataclass
class RevisionView:
    revision: str
    index: RepoIndex
    sources: dict[str, bytes]
    lines: dict[str, list[str]]
    refs: list[DefRef]
    by_key: dict[tuple[str, str, str, int], DefRef]
    by_file: dict[str, list[DefRef]]
    by_qname: dict[str, list[DefRef]]

    @classmethod
    def build(cls, revision: str, index: RepoIndex, sources: dict[str, bytes]) -> RevisionView:
        lines = {
            path: source.decode("utf-8", "replace").splitlines() for path, source in sources.items()
        }
        groups: dict[tuple[str, str, str], list[SymbolSpan]] = defaultdict(list)
        for span in index.definition_spans():
            symbol = span.symbol
            groups[(symbol.file, symbol.qualified_name, symbol.kind)].append(span)
        refs: list[DefRef] = []
        for (file, qualified_name, kind), spans in sorted(groups.items()):
            ordered = sorted(
                spans,
                key=lambda item: (item.symbol.line, item.start_line, item.end_line),
            )
            for occurrence, span in enumerate(ordered):
                refs.append(
                    DefRef(
                        revision=revision,
                        key=(file, qualified_name, kind, occurrence),
                        symbol=span.symbol,
                        start_line=span.start_line,
                        end_line=span.end_line,
                    )
                )
        refs.sort(
            key=lambda ref: (
                ref.symbol.file,
                ref.start_line,
                ref.symbol.line,
                ref.symbol.qualified_name,
            )
        )
        by_key = {ref.key: ref for ref in refs}
        by_file: dict[str, list[DefRef]] = defaultdict(list)
        by_qname: dict[str, list[DefRef]] = defaultdict(list)
        for ref in refs:
            by_file[ref.symbol.file].append(ref)
            by_qname[ref.symbol.qualified_name].append(ref)
        return cls(
            revision=revision,
            index=index,
            sources=sources,
            lines=lines,
            refs=refs,
            by_key=by_key,
            by_file=dict(by_file),
            by_qname=dict(by_qname),
        )

    def ref_at_line(self, file: str, line: int) -> DefRef | None:
        best: DefRef | None = None
        best_key: tuple[int, int, int] | None = None
        for ref in self.by_file.get(file, []):
            if ref.start_line <= line <= ref.end_line:
                key = (ref.start_line, -ref.end_line, ref.symbol.line)
                if best_key is None or key > best_key:
                    best = ref
                    best_key = key
        return best

    def line_text(self, file: str, line: int) -> str:
        lines = self.lines.get(file, [])
        if 1 <= line <= len(lines):
            return lines[line - 1]
        return ""

    def context_ref(
        self, qualified_name: str, target_name: str, target: RepoIndex
    ) -> DefRef | None:
        refs = self.by_qname.get(qualified_name, [])
        if not refs:
            return None
        if len(refs) == 1:
            return refs[0]
        for site in target.call_sites(qualified_name):
            if site.resolution == "internal" and site.target == target_name:
                for ref in refs:
                    if ref.symbol.file == site.file and ref.start_line <= site.line <= ref.end_line:
                        return ref
        return refs[0]


@dataclass
class ImpactNode:
    id: str
    ref: DefRef
    change: str
    depth: int
    snippet_line: int
    snippet_text: str

    def as_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "qualified_name": self.ref.symbol.qualified_name,
            "kind": self.ref.symbol.kind,
            "change": self.change,
            "revision": self.ref.revision,
            "file": self.ref.symbol.file,
            "line": self.ref.symbol.line,
            "depth": self.depth,
            "snippet": {"line": self.snippet_line, "text": self.snippet_text},
        }


def _node_id(ref: DefRef, change: str) -> str:
    file, qualified_name, kind, occurrence = ref.key
    return f"{ref.revision}:{change}:{file}:{qualified_name}:{kind}:{ref.symbol.line}:{occurrence}"


def _affected_lines(
    view: RevisionView, changed: dict[str, list[int]]
) -> dict[tuple[str, str, str, int], int]:
    first: dict[tuple[str, str, str, int], int] = {}
    for file, line_numbers in changed.items():
        if file not in view.sources:
            continue
        for line in sorted(line_numbers):
            ref = view.ref_at_line(file, line)
            if ref is None:
                continue
            previous = first.get(ref.key)
            if previous is None or line < previous:
                first[ref.key] = line
    return first


def _deleted_refs(
    view: RevisionView, deleted: dict[str, list[int]]
) -> set[tuple[str, str, str, int]]:
    keys: set[tuple[str, str, str, int]] = set()
    for file, line_numbers in deleted.items():
        if file not in view.sources:
            continue
        for line in sorted(line_numbers):
            ref = view.ref_at_line(file, line)
            if ref is not None:
                keys.add(ref.key)
    return keys


def build_impact_report(root: Path, base_revision: str, head_revision: str) -> dict[str, Any]:
    repo_root, package_rel, package_name = resolve_repository(root)
    base = resolve_commit(repo_root, base_revision)
    head = resolve_commit(repo_root, head_revision)
    ensure_package_in_revisions(repo_root, package_rel, base, head)

    base_sources = read_snapshot(repo_root, base, package_rel)
    head_sources = read_snapshot(repo_root, head, package_rel)

    if base == head:
        return {"schema_version": 1, "base": base, "head": head, "nodes": [], "edges": []}

    diff = diff_snapshots(repo_root, base, head, package_rel)
    base_index = RepoIndex.build_from_snapshot(package_name, package_rel, base_sources)
    head_index = RepoIndex.build_from_snapshot(package_name, package_rel, head_sources)
    base_view = RevisionView.build("base", base_index, base_sources)
    head_view = RevisionView.build("head", head_index, head_sources)

    affected_head = _affected_lines(head_view, diff.added_lines)
    affected_base = _deleted_refs(base_view, diff.deleted_lines)

    nodes_by_id: dict[str, ImpactNode] = {}
    existing_key: dict[tuple[str, tuple[str, str, str, int]], str] = {}
    queue: deque[str] = deque()
    edges: set[tuple[str, str]] = set()

    def add_node(ref: DefRef, change: str, depth: int, snippet_line: int) -> str:
        node_id = _node_id(ref, change)
        if node_id in nodes_by_id:
            return node_id
        node = ImpactNode(
            id=node_id,
            ref=ref,
            change=change,
            depth=depth,
            snippet_line=snippet_line,
            snippet_text=(head_view if ref.revision == "head" else base_view).line_text(
                ref.symbol.file, snippet_line
            ),
        )
        nodes_by_id[node_id] = node
        return node_id

    changed_ids: list[str] = []
    for ref in head_view.refs:
        if ref.key in base_view.by_key:
            if ref.key in affected_head or ref.key in affected_base:
                snippet_line = affected_head.get(ref.key, ref.symbol.line)
                node_id = add_node(ref, "modified", 0, snippet_line)
                changed_ids.append(node_id)
                existing_key[("head", ref.key)] = node_id
        else:
            snippet_line = affected_head.get(ref.key, ref.symbol.line)
            node_id = add_node(ref, "added", 0, snippet_line)
            changed_ids.append(node_id)
            existing_key[("head", ref.key)] = node_id

    for ref in base_view.refs:
        if ref.key in head_view.by_key:
            continue
        if ref.key in affected_base or ref.symbol.file in diff.deleted_files:
            node_id = add_node(ref, "removed", 0, ref.symbol.line)
            changed_ids.append(node_id)
            existing_key[("base", ref.key)] = node_id

    for node_id in sorted(
        changed_ids, key=lambda item: (nodes_by_id[item].depth, nodes_by_id[item].id)
    ):
        queue.append(node_id)

    views = {"base": base_view, "head": head_view}
    while queue:
        node_id = queue.popleft()
        node = nodes_by_id[node_id]
        if node.depth >= 2:
            continue
        view = views[node.ref.revision]
        target_name = node.ref.symbol.qualified_name
        for caller_name in view.index.caller_names(target_name):
            caller_ref = view.context_ref(caller_name, target_name, view.index)
            if caller_ref is None:
                continue
            key = (node.ref.revision, caller_ref.key)
            caller_id = existing_key.get(key)
            if caller_id is None:
                depth = node.depth + 1
                if depth > 2:
                    continue
                caller_id = add_node(caller_ref, "context", depth, caller_ref.symbol.line)
                existing_key[key] = caller_id
                queue.append(caller_id)
            edges.add((caller_id, node_id))

    nodes = sorted(
        nodes_by_id.values(),
        key=lambda node: (
            node.depth,
            node.ref.revision,
            node.ref.symbol.file,
            node.ref.symbol.line,
            node.ref.symbol.qualified_name,
            node.change,
            node.id,
        ),
    )
    edge_list = [{"from": source, "to": target} for source, target in sorted(edges)]
    return {
        "schema_version": 1,
        "base": base,
        "head": head,
        "nodes": [node.as_json() for node in nodes],
        "edges": edge_list,
    }


def write_html_report(data: dict[str, Any], path: Path) -> None:
    from repo_map.impact_html import render_html

    try:
        path.write_text(render_html(data), encoding="utf-8")
    except OSError as error:
        raise ImpactError(f"cannot write HTML report to {path}: {error}") from error
