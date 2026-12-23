# Layout recipes

## Contents

- [Grid patterns](#grid-patterns)
- [Routing techniques](#routing-techniques)
- [Fixing lint issues](#fixing-lint-issues)

## Grid patterns

**System context / container view** (left to right):

```
col 0        col 1          col 2 (group: app)     col 3 (group: data)   col 4 (group: third party)
users   ->   edge/CDN  ->   services (rows 0..n)   stores (rows 0..n)    vendors
```

**Deployment** (nested groups): outer group = cloud account or region, inner group = cluster or
network, innermost = namespace or node pool. Put managed services in a sibling group in the same
outer group. CI/CD sits in column 0 with `deploy` edges into the cluster.

**Layered stack** (top to bottom): one row per layer, `span` the full width for shared layers
(for example an API gateway spanning 3 columns), and use `from_side: "b"`, `to_side: "t"`.

**Data flow / pipeline**: one row, sources in col 0, transforms in the middle, sinks at the end.
Fan-out: give each sink its own row in the last column; the renderer spreads attachments.

**ERD**: `kind: "table"` nodes, `uniform_rows: false`, `col_gap` 110 or more so `N:1` labels fit.
Edges point from the referencing table (FK side) to the referenced table.

**Drill-down**: copy the overview spec, keep the ids of the components you zoom into, delete the
rest, and add their internals. Readers recognise components by id and logo.

## Routing techniques

1. **Let auto-routing try first.** Facing sides, evenly spread ports and offset parallel channels
   handle most diagrams.
2. **Choose sides** when an edge must leave from the top or bottom: `"from_side": "b", "to_side": "t"`.
3. **Move the middle segment** with `channel` (x for left/right routes, y for top/bottom routes).
4. **Go around** with `via` waypoints in an empty corridor: the gap between columns, above the top
   row (keep y > 80 when the header is shown), or below the last row.
5. **Same-side detours**: `"from_side": "b", "to_side": "b", "channel": <y below both>` draws a U
   under the nodes, useful for long return paths.
6. **Move the label** with `label_seg` (segment index) or `label_pos` when the longest segment is busy.

Read node and group boxes from a first build: every element carries `data-box="x,y,w,h"`.

```bash
grep -o 'data-id="[^"]*" data-kind="[^"]*" data-box="[^"]*"' diagrams/01-system.svg
```

## Fixing lint issues

| Issue | Typical cause | Fix |
| --- | --- | --- |
| `overflow` | label or sub-line too long for the box | shorten the text, add `\n`, raise `span`, or raise `layout.col_width` |
| `node-overlap` | two nodes in one cell, fractional rows too close | move one to a free cell; check duplicate `col`/`row` |
| `edge-x-node` | straight route passes a node between source and target | route with `via` through a corridor, or pick other sides |
| `edge-x-label` | edge crosses a group title or another label | move the edge `channel`, or move the other label with `label_seg` |
| `label-x` | label sits on a node or another label | `label_seg`, `label_pos`, or widen `col_gap` / `col_gaps` |
| `straddle` | a non-member lies inside a group frame, or groups overlap | move the node out of the group's cell block, or add it to `members` |
| `header` | node inside a group's title band | usually an absolute `y`; switch to grid placement |
| `edge-overlap` | two unrelated edges share a line | set different `channel` values (12 px apart or more) |
| `canvas` | element outside the drawable area | remove negative coordinates; keep `via` y > 80 with a header |

Fix the cause, rebuild, and repeat until the build prints `OK`. Two or three passes is normal for
a dense diagram. If an issue keeps returning, the diagram is too dense: split it.
