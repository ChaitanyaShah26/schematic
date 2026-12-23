# Spec reference

A spec is one JSON (or YAML, with PyYAML installed) object per diagram. The JSON Schema in
`assets/schema/diagram.schema.json` gives editors completion; add
`"$schema": "<path>/diagram.schema.json"` to a spec to use it.

## Contents

- [Top level](#top-level)
- [Graph: nodes](#graph-nodes)
- [Graph: groups](#graph-groups)
- [Graph: edges](#graph-edges)
- [Sequence](#sequence)
- [Details panel](#details-panel)
- [Legend and sources](#legend-and-sources)

## Top level

| Field | Default | Notes |
| --- | --- | --- |
| `id` | required | Output file stem. Letters, digits, `._:-`. Use `NN-kebab-name`. |
| `title` | required | Short noun phrase: "Checkout: request flow". |
| `type` | `graph` | `graph` or `sequence`. |
| `number` | `""` | Rendered as `NN · Title`. |
| `subtitle` | `""` | One sentence stating what to notice. |
| `header` | `true` | `false` removes the title band (figures captioned by a document). |
| `background` | `paper` | `paper` (solid, default), `dots` (faint dot matrix, good for large canvases) or `transparent` (pair with `--transparent`). |
| `width` | auto | Minimum width in px; content decides otherwise. |
| `logo_dirs` | `[]` | Project logo folders relative to the spec (`<id>.svg`, optional `catalog.json`), searched before the curated index. |
| `layout` | see below | Grid sizes. |
| `legend` | auto | See [Legend and sources](#legend-and-sources). |
| `sources` | `[]` | Up to 5 evidence lines printed at the bottom. |

`layout` keys: `col_width` (220), `col_gap` (96), `row_gap` (48), `row_height` (60, minimum),
`uniform_rows` (true: boxes in a row share the tallest height), `col_gaps` / `row_gaps`
(per-index overrides, for example `{"3": 160}` widens the gap before column 3).

Gaps grow automatically to fit group frames, so you rarely need overrides. Use them when edge
labels need a wider channel.

## Graph: nodes

| Field | Default | Notes |
| --- | --- | --- |
| `id` | required | Stable across a diagram set. Shown in small mono type under the label unless `show_id: false`. |
| `label` | required | Name. `\n` forces a line break; long text wraps. |
| `sub` | `""` | Technology and role, for example `FastAPI · 3 replicas`. |
| `icon` | none | Curated logo id or alias (`fetch_logos.py list`), or an upstream reference: `si:<slug>`, `devicon:<name>[:<variant>]`, `lucide:<name>`. |
| `kind` | `box` | `box`, `table` (ERD; uses `fields`) or `note` (text panel; uses `lines`, `tone`). |
| `col`, `row` | `0` | Grid cell. Fractions (`1.5`) place a node between cells. |
| `span`, `rows` | `1` | Columns / rows covered. |
| `x`, `y`, `w`, `h` | auto | Absolute override in px. Use rarely; the grid keeps sets consistent. |
| `status` | `verified` | `verified`, `inferred`, `proposed`, `deprecated`, `external`. |
| `badge`, `badge_tone` | none, `critical` | Outlined tag on the top-right border, for finding ids. Tones: `critical`, `high`, `medium`, `low`, `info`, `target`. |
| `tag` | `""` | Display id when one component appears twice in one diagram. |
| `fields` | `[]` | Tables: `{"name": "id", "type": "uuid", "key": "pk"}`; key is `pk`, `fk` or `uq`. |
| `lines` | `[]` | Notes: body lines. A line wrapped in `**...**` renders bold. |
| `details` | `{}` | Viewer details panel. |

## Graph: groups

`{"id", "label", "members", "icon", "tone", "status", "pad"}`. `members` lists node ids and/or
other group ids (nesting is unlimited). The frame is the bounding box of its members plus
padding. The caption (icon or tone dot, then label) sits on the top outline, and a 30 px band
under it keeps members clear of the caption. Tones: `slate`, `blue`, `indigo`, `violet`, `green`, `teal`,
`amber`, `rose`. `status: proposed` or `inferred` draws a dashed frame.

Every member of a group should sit in a contiguous block of cells. A non-member inside the
frame's box is reported by the lint as `straddle`.

## Graph: edges

| Field | Default | Notes |
| --- | --- | --- |
| `from`, `to` | required | Node ids. |
| `label` | `""` | Protocol or verb. `\n` for two lines. |
| `kind` | `secondary` | `primary`, `secondary`, `async`, `event`, `deploy`, `problem`, `proposed`, `return`. |
| `from_side`, `to_side` | auto | `l`, `r`, `t`, `b`. Auto picks facing sides. |
| `from_offset`, `to_offset` | auto | Attachment point along the side: fraction -0.5..0.5, or px when the absolute value is above 1. Auto spreads several edges on one side evenly. |
| `channel` | midpoint | x (for left/right routes) or y (for top/bottom routes) of the middle segment. Same-side routes (`b` to `b`) use it as the detour line. |
| `via` | `[]` | Waypoints `[[x, y], ...]`; elbows are inserted so the route stays orthogonal. |
| `label_pos`, `label_seg` | longest segment | Absolute label centre, or index of the segment that carries the label. |
| `arrow` | `end` | `end`, `both`, `none`. |
| `details` | `{}` | Viewer details panel for the connection. |

Coordinates for `via`, `channel` and `label_pos` are SVG pixels. Read node boxes from the
`data-box="x,y,w,h"` attributes of a first build to compute them.

## Sequence

```json
{
  "type": "sequence", "id": "02-login", "title": "Login",
  "participants": [{"id": "web", "label": "Web app", "icon": "react"}, {"id": "api", "label": "Auth API", "icon": "nodejs"}],
  "steps": [
    {"from": "web", "to": "api", "label": "POST /login", "kind": "primary"},
    {"from": "api", "to": "api", "label": "verify hash"},
    {"frame": "alt", "label": "valid", "steps": [{"from": "api", "to": "web", "label": "200 + cookie", "kind": "return"}],
     "else": {"label": "invalid", "steps": [{"from": "api", "to": "web", "label": "401", "kind": "return"}]}},
    {"note": "Cookie is HttpOnly, SameSite=Lax.", "over": ["web", "api"]},
    {"divider": "later"}
  ]
}
```

Step forms: message (`from`, `to`, `label`, `kind`; `from == to` draws a self-call), `note`
(`over` lists the participants it spans), `divider`, and `frame` (`alt`, `opt`, `loop`, `par`,
`critical`) with nested `steps` and an optional `else`. `numbered: false` drops message numbers.
`layout.col_width` sets the minimum participant width.

## Details panel

`details` on nodes, edges and participants appears in the HTML viewer when the item is clicked:

```json
"details": {
  "description": "Owns carts and orders.",
  "evidence": ["services/orders/main.py:12", "deploy/orders.yaml:4"],
  "links": [{"label": "Runbook", "url": "https://example.com/runbook"}],
  "owner": "checkout team",
  "runtime": "Python 3.12"
}
```

Other string keys render as facts. Only `http(s)` links are rendered. Never put secrets,
credentials or personal data in details; the HTML is meant to be shared.

## Legend and sources

The legend is generated from what the diagram uses. Override with:

```json
"legend": {"names": {"secondary": "foreign key (N:1)"}, "edges": ["primary", "async"],
           "statuses": ["verified", "proposed"], "badges": "finding ID", "show": true}
```

A single `verified` status is omitted automatically because it carries no information.
`sources` lines sit under the legend; use them for evidence ("Source: deploy/*.yaml; metrics
from the last 7 days") and for disclosures ("No official mark for X; generic glyph used").
