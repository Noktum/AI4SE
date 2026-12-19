# ruff: noqa: E501
"""Standalone interactive HTML report for impact data."""

from __future__ import annotations

import html
import json
from typing import Any


def _script_json(data: dict[str, Any]) -> str:
    text = json.dumps(data, ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _status(change: str) -> str:
    return html.escape(change)


def _node_card(node: dict[str, Any], base: str, head: str) -> str:
    commit = base if node["revision"] == "base" else head
    node_id = html.escape(node["id"])
    qname = html.escape(node["qualified_name"])
    file_name = html.escape(node["file"])
    change = _status(node["change"])
    return (
        f'<button type="button" class="node-card status-{change}" '
        f'data-id="{node_id}" data-depth="{node["depth"]}" '
        f'data-revision="{node["revision"]}">'
        f'<span class="node-status">{change}</span>'
        f'<span class="node-name">{qname}</span>'
        f'<span class="node-meta">{file_name}:{node["line"]} · {node["revision"]} '
        f"<code>{html.escape(commit[:12])}</code></span>"
        f"</button>"
    )


def _details(node: dict[str, Any] | None, base: str, head: str) -> str:
    if node is None:
        return '<div id="details-body" class="empty">Select a node</div>'
    commit = base if node["revision"] == "base" else head
    snippet = node["snippet"]
    snippet_line_label = ""
    if snippet["line"] != node["line"]:
        snippet_line_label = (
            f'<div class="snippet-line-label">Snippet line: {snippet["line"]}</div>'
        )
    return (
        '<div id="details-body">'
        f"<h2>{html.escape(node['qualified_name'])}</h2>"
        f'<p><span class="badge status-{_status(node["change"])}">'
        f"{_status(node['change'])}</span> "
        f"kind: {html.escape(node['kind'])}</p>"
        f"<dl>"
        f"<dt>File</dt><dd>{html.escape(node['file'])}</dd>"
        f"<dt>Definition line</dt><dd>{node['line']}</dd>"
        f"<dt>Revision</dt><dd>{node['revision']} "
        f"<code>{html.escape(commit)}</code></dd>"
        f"<dt>Depth</dt><dd>{node['depth']}</dd>"
        f"</dl>"
        f'<div class="snippet-box">'
        f'<div class="snippet-head">Snippet {snippet_line_label}</div>'
        f'<pre class="snippet"><code>{html.escape(snippet["text"])}</code></pre>'
        f"</div>"
        f"</div>"
    )


def render_html(data: dict[str, Any]) -> str:
    nodes = data["nodes"]
    edges = data["edges"]
    base = data["base"]
    head = data["head"]
    by_id = {node["id"]: node for node in nodes}
    first_node = nodes[0] if nodes else None

    columns = []
    for depth in (0, 1, 2):
        cards = "".join(_node_card(node, base, head) for node in nodes if node["depth"] == depth)
        columns.append(
            f'<section class="column" data-column-depth="{depth}">'
            f"<h3>Depth {depth} <small>({sum(1 for n in nodes if n['depth'] == depth)})</small></h3>"
            f'<div class="column-cards">{cards}</div>'
            f"</section>"
        )

    edge_items = []
    for edge in edges:
        source = by_id[edge["from"]]
        target = by_id[edge["to"]]
        edge_items.append(
            f'<li class="edge-item" data-from="{html.escape(edge["from"])}" '
            f'data-to="{html.escape(edge["to"])}">'
            f"{html.escape(source['qualified_name'])} → "
            f"{html.escape(target['qualified_name'])}</li>"
        )
    edges_markup = "".join(edge_items)

    if nodes:
        body = (
            '<div class="report-grid">'
            f'<div class="graph-wrap"><svg id="edge-canvas" aria-hidden="true"></svg>'
            f'<div class="columns">{"".join(columns)}</div></div>'
            '<aside class="details" id="details">'
            f"{_details(first_node, base, head)}"
            "<h3>Edges</h3>"
            f'<ul id="edge-list" class="edge-list">{edges_markup}</ul>'
            "</aside>"
            "</div>"
        )
    else:
        body = (
            '<div class="empty-report">'
            "<h2>No changes in the selected package</h2>"
            "<p>There are no added, modified or removed definitions between these commits.</p>"
            "</div>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>repo-map impact</title>
<style>
:root {{ font-family: system-ui, sans-serif; color: #1f2937; background: #f8fafc; }}
body {{ margin: 0; }}
header {{ padding: 1rem 1.5rem; background: #111827; color: #f9fafb; }}
header h1 {{ margin: 0 0 .35rem; font-size: 1.25rem; }}
header code {{ color: #bfdbfe; }}
.toolbar {{ display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; margin-top: .65rem; }}
.toolbar button {{ cursor: pointer; padding: .35rem .8rem; border-radius: .4rem; border: 1px solid #60a5fa; background: #1f2937; color: #f9fafb; }}
.toolbar button.active {{ background: #2563eb; border-color: #93c5fd; }}
.report-grid {{ display: grid; grid-template-columns: minmax(0, 1fr) 24rem; gap: 1rem; padding: 1rem; }}
.graph-wrap {{ position: relative; overflow: auto; background: #fff; border: 1px solid #cbd5e1; border-radius: .5rem; min-height: 24rem; }}
#edge-canvas {{ position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; }}
.columns {{ position: relative; z-index: 1; display: grid; grid-template-columns: repeat(3, minmax(14rem, 1fr)); gap: 2rem; padding: 1rem; align-items: start; }}
.column h3 {{ font-size: .9rem; color: #475569; margin: 0 0 .5rem; }}
.column-cards {{ display: flex; flex-direction: column; gap: .75rem; }}
.node-card {{ text-align: left; cursor: pointer; display: flex; flex-direction: column; gap: .25rem; padding: .6rem .75rem; border-radius: .45rem; border: 1px solid #94a3b8; background: #fff; color: inherit; font: inherit; }}
.node-card:hover {{ border-color: #2563eb; box-shadow: 0 0 0 1px #2563eb; }}
.node-card.selected {{ border-color: #2563eb; box-shadow: 0 0 0 2px #2563eb; }}
.node-card.hidden {{ display: none; }}
.node-status {{ display: inline-block; align-self: flex-start; font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .03em; padding: .1rem .35rem; border-radius: .25rem; background: #e2e8f0; }}
.status-added .node-status, .badge.status-added {{ background: #bbf7d0; color: #14532d; }}
.status-modified .node-status, .badge.status-modified {{ background: #fde68a; color: #78350f; }}
.status-removed .node-status, .badge.status-removed {{ background: #fecaca; color: #7f1d1d; }}
.status-context .node-status, .badge.status-context {{ background: #dbeafe; color: #1e3a8a; }}
.node-name {{ font-weight: 600; word-break: break-word; }}
.node-meta {{ font-size: .78rem; color: #64748b; word-break: break-word; }}
.details {{ background: #fff; border: 1px solid #cbd5e1; border-radius: .5rem; padding: 1rem; max-height: 80vh; overflow: auto; }}
.details h2 {{ font-size: 1rem; margin-top: 0; word-break: break-word; }}
.details dl {{ display: grid; grid-template-columns: auto 1fr; gap: .25rem .75rem; font-size: .85rem; }}
.details dt {{ color: #64748b; }}
.details dd {{ margin: 0; word-break: break-word; }}
.badge {{ display: inline-block; padding: .1rem .4rem; border-radius: .25rem; font-size: .78rem; font-weight: 700; }}
.snippet-head {{ font-size: .8rem; color: #475569; margin-bottom: .25rem; }}
.snippet-line-label {{ color: #1d4ed8; font-weight: 600; }}
.snippet {{ margin: 0; padding: .75rem; background: #0f172a; color: #e2e8f0; border-radius: .4rem; overflow: auto; white-space: pre-wrap; word-break: break-word; }}
.edge-list {{ margin: 0; padding-left: 1.1rem; font-size: .82rem; }}
.edge-item.hidden {{ display: none; }}
.empty-report {{ padding: 3rem 1.5rem; text-align: center; }}
@media (max-width: 900px) {{ .report-grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>repo-map impact</h1>
  <div>BASE <code>{html.escape(base)}</code> · HEAD <code>{html.escape(head)}</code></div>
  <div class="toolbar">
    <span>Depth:</span>
    <button type="button" id="depth-1" data-depth-limit="1">Depth 1</button>
    <button type="button" id="depth-2" data-depth-limit="2" class="active">Depth 2</button>
    <span id="counts">{len(nodes)} nodes · {len(edges)} edges</span>
  </div>
</header>
<main>
{body}
</main>
<script type="application/json" id="impact-data">{_script_json(data)}</script>
<script>
(function () {{
  const data = JSON.parse(document.getElementById('impact-data').textContent);
  const nodesById = Object.fromEntries(data.nodes.map(n => [n.id, n]));
  const byId = id => document.getElementById(id);
  const escapeHtml = value => String(value)
    .replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  let depthLimit = 2;
  let selectedId = data.nodes.length ? data.nodes[0].id : null;

  function commitFor(node) {{
    return node.revision === 'base' ? data.base : data.head;
  }}

  function renderDetails() {{
    const container = byId('details');
    if (!container) return;
    const body = byId('details-body');
    const node = selectedId ? nodesById[selectedId] : null;
    let html = '';
    if (!node) {{
      html = '<div id="details-body" class="empty">Select a node</div>';
    }} else {{
      const snippet = node.snippet;
      const label = snippet.line !== node.line
        ? `<span class="snippet-line-label">Snippet line: ${{snippet.line}}</span>`
        : '';
      html = `<div id="details-body">
        <h2>${{escapeHtml(node.qualified_name)}}</h2>
        <p><span class="badge status-${{escapeHtml(node.change)}}">${{escapeHtml(node.change)}}</span>
        kind: ${{escapeHtml(node.kind)}}</p>
        <dl>
          <dt>File</dt><dd>${{escapeHtml(node.file)}}</dd>
          <dt>Definition line</dt><dd>${{node.line}}</dd>
          <dt>Revision</dt><dd>${{escapeHtml(node.revision)}} <code>${{escapeHtml(commitFor(node))}}</code></dd>
          <dt>Depth</dt><dd>${{node.depth}}</dd>
        </dl>
        <div class="snippet-box">
          <div class="snippet-head">Snippet ${{label}}</div>
          <pre class="snippet"><code>${{escapeHtml(snippet.text)}}</code></pre>
        </div>
      </div>`;
    }}
    const edges = byId('edge-list');
    const edgesHtml = edges ? edges.outerHTML : '';
    container.innerHTML = html + '<h3>Edges</h3>' + edgesHtml;
    applyDepth();
  }}

  function visible(id) {{
    const node = nodesById[id];
    return node && node.depth <= depthLimit;
  }}

  function applyDepth() {{
    document.querySelectorAll('.node-card').forEach(card => {{
      const node = nodesById[card.dataset.id];
      card.classList.toggle('hidden', !node || node.depth > depthLimit);
      card.classList.toggle('selected', card.dataset.id === selectedId);
    }});
    document.querySelectorAll('.edge-item').forEach(item => {{
      item.classList.toggle('hidden', !(visible(item.dataset.from) && visible(item.dataset.to)));
    }});
    byId('depth-1').classList.toggle('active', depthLimit === 1);
    byId('depth-2').classList.toggle('active', depthLimit === 2);
    drawEdges();
  }}

  function drawEdges() {{
    const wrap = document.querySelector('.graph-wrap');
    const svg = byId('edge-canvas');
    if (!wrap || !svg) return;
    const rect = wrap.getBoundingClientRect();
    svg.setAttribute('width', rect.width);
    svg.setAttribute('height', rect.height);
    svg.innerHTML = '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker></defs>';
    const wrapRect = wrap.getBoundingClientRect();
    for (const edge of data.edges) {{
      if (!visible(edge.from) || !visible(edge.to)) continue;
      const source = document.querySelector(`.node-card[data-id="${{CSS.escape(edge.from)}}"]`);
      const target = document.querySelector(`.node-card[data-id="${{CSS.escape(edge.to)}}"]`);
      if (!source || !target) continue;
      const a = source.getBoundingClientRect();
      const b = target.getBoundingClientRect();
      const x1 = a.right - wrapRect.left + wrap.scrollLeft;
      const y1 = a.top + a.height / 2 - wrapRect.top + wrap.scrollTop;
      const x2 = b.left - wrapRect.left + wrap.scrollLeft;
      const y2 = b.top + b.height / 2 - wrapRect.top + wrap.scrollTop;
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      line.setAttribute('x1', x1);
      line.setAttribute('y1', y1);
      line.setAttribute('x2', x2);
      line.setAttribute('y2', y2);
      line.setAttribute('stroke', '#64748b');
      line.setAttribute('stroke-width', '1.5');
      line.setAttribute('marker-end', 'url(#arrow)');
      svg.appendChild(line);
    }}
  }}

  document.querySelectorAll('.node-card').forEach(card => {{
    card.addEventListener('click', () => {{
      selectedId = card.dataset.id;
      renderDetails();
    }});
  }});
  byId('depth-1').addEventListener('click', () => {{ depthLimit = 1; applyDepth(); }});
  byId('depth-2').addEventListener('click', () => {{ depthLimit = 2; applyDepth(); }});
  window.addEventListener('resize', drawEdges);
  applyDepth();
}})();
</script>
</body>
</html>
"""
