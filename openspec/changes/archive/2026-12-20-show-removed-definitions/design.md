## Context

The impact report builds nodes from the snapshots named by the two Git revisions.

## Decisions

Keep each removed definition and its location from `BASE`. Resolve removed nodes and their
callers against the `BASE` call graph, so callers that were already updated in `HEAD` still
appear. Traverse `HEAD` for added and modified definitions; both traversals share the same
depth-1/depth-2 node rules and emit edges only between nodes of the same revision.

Read snippets for each node from the revision it belongs to: `BASE` for removed nodes and
`BASE` context callers, `HEAD` for added, modified and `HEAD` context nodes. A removed node's
snippet is its definition line in `BASE`. A deleted file still yields a removed module node
from `BASE`, and a new file yields an added module node from `HEAD`.

Label the source revision and full commit hash when rendering any node's details. Open all
source snippets against the revision stored in the node.
