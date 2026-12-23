---
name: schematic
description: Creates architecture, deployment, data-flow, sequence and ERD diagrams that use official technology logos, and exports each one as SVG, PNG and a single-file interactive HTML viewer (pan/zoom, light/dark, details panel, export, print). Diagrams are built from a JSON spec by a bundled renderer with a calm, editorial house style and checked by a headless-browser layout lint, so output is identical across machines and agents. Use when the user asks for a system, architecture, infrastructure, stack, service-topology, request-flow, sequence, data-model or ERD diagram or figure, wants a codebase or project mapped as a diagram, or wants diagrams with real product logos.
license: MIT
compatibility: Requires Python 3.9+ (standard library only) and a Chromium-family browser (Chrome, Chromium, Edge, or `npx playwright install chromium`) for PNG export and layout lint. Logos are downloaded once from pinned upstream releases and cached; offline use needs a prefetch or a project logo folder.
metadata:
  author: Chaitanya Shah (@ChaitanyaShah26)
  version: "1.0.0"
  spec: agentskills.io
---

# Schematic

Spec in, three files out: `<id>.svg`, `<id>.png` and `<id>.html`. You write a JSON spec; the
bundled renderer owns every pixel decision (fonts, colours, spacing, routing, key), so the
same spec renders the same diagram for every user and every agent.

All paths below are relative to this skill's directory.

## Workflow

Copy this checklist into your working notes and tick items as you go:

```
- [ ] 1. Intake: diagram set, type, audience and source of truth agreed (ask only what is missing)
- [ ] 2. Facts gathered; each component traced to code, config or the user's description
- [ ] 3. Logos resolved for every technology (no generic glyph where an official mark exists)
- [ ] 4. Spec written (one JSON file per diagram, stable ids across the set)
- [ ] 5. Built with lint: exit code 0, zero issues
- [ ] 6. PNG inspected against references/review-checklist.md
- [ ] 7. Delivered: file list, one-line caption per diagram, assumptions stated
```

### 1. Intake

Work out these five things before drawing. Take them from the request, the conversation or the
repository first; ask only for what you cannot infer.

| Need | Default when the user does not say | Ask when |
| --- | --- | --- |
| Question the diagram answers | the obvious one for the request ("what talks to what") | the request is a topic, not a question ("diagram our platform") |
| Source of truth | the open repository, else the user's description | several repos or environments exist and the right one is unclear |
| Scope and depth | one overview, 6 to 14 nodes | the system is large: offer overview plus drill-downs and confirm |
| Audience and destination | engineers; README or wiki | slides, papers or print (changes `header`, `background`, themes) |
| State | current state | words like "target", "proposal", "migration" appear |

How to ask: one message, at most five short questions, each with your proposed default so the
user can answer "yes" or change one item. Never ask about styling the house style already fixes
(fonts, colours, spacing). If the user wants you to proceed without answers, proceed and list
the defaults you chose in the delivery note. Ask again mid-task only when a fact is contradictory
(code and the user disagree) or a component cannot be identified; mark it `inferred` otherwise.

### 2. Scope and gather facts

Pick the diagram type from what the reader must understand:

| Reader question | Spec `type` | Pattern |
| --- | --- | --- |
| What are the parts and who talks to whom? | `graph` | system context / container view |
| Where does it run? | `graph` | deployment: nested groups (cloud > cluster > namespace) |
| How does data move and where is it stored? | `graph` | data flow, left to right |
| What happens, in order, for one request? | `sequence` | participants + numbered messages |
| What does the schema look like? | `graph` with `kind: "table"` nodes | ERD |
| What changes in the target state? | `graph` | same ids as current state, `status: proposed` / `deprecated` |

One diagram answers one question. Keep 6 to 14 nodes; split into a set (overview plus drill-downs)
rather than cramming. When a set is requested, number them (`01`, `02`, ...) and reuse the same
node ids and labels for the same component in every diagram.

- From a codebase: read entry points, service manifests, container/deploy files, env/config
  templates, client SDK imports and DB models. Record `path:line` for each component and edge;
  put them in `details.evidence` so the viewer shows them.
- From a description: draw only what the user stated. Anything you infer gets `status: "inferred"`.
- Never invent replicas, versions, ports or vendors. Leave a sub-line out rather than guess.

### 3. Resolve logos

No logo files ship with the skill. A curated index maps ids to pinned upstream files with a
SHA-256; files download once and are cached.

```bash
python3 scripts/fetch_logos.py list                 # curated ids and aliases
python3 scripts/fetch_logos.py search keycloak      # curated match, or the exact upstream value (si:..., devicon:...)
python3 scripts/fetch_logos.py prefetch specs/*.json  # download what the specs use (needed before offline work)
```

Use a curated id when one exists, otherwise the upstream reference that `search` prints
(`"icon": "si:temporal"`). Vendor-only marks go into a project folder with `fetch_logos.py add`
and `"logo_dirs": ["logos"]`. Rules and offline options: [references/logos.md](references/logos.md).
The same technology always gets the same id across a set; generic glyphs (`database`, `queue`,
`server`, `table`...) are for concepts, never stand-ins for a product that has a mark.

### 4. Write the spec

Start from the closest example in `examples/` and edit it. Full field reference:
[references/spec-reference.md](references/spec-reference.md). Layout patterns per diagram type:
[references/layout-recipes.md](references/layout-recipes.md).

Minimal graph:

```json
{
  "id": "01-system-context", "number": "01", "title": "Payments: system context",
  "subtitle": "One sentence that states the takeaway.",
  "groups": [{"id": "g-app", "label": "Kubernetes cluster", "icon": "kubernetes", "tone": "blue", "members": ["api"]}],
  "nodes": [
    {"id": "user", "label": "Customer", "icon": "user", "col": 0, "row": 0, "show_id": false},
    {"id": "api", "label": "Payments API", "sub": "Go · gRPC", "icon": "go", "col": 1, "row": 0},
    {"id": "db", "label": "PostgreSQL", "sub": "ledger", "icon": "postgresql", "col": 2, "row": 0}
  ],
  "edges": [
    {"from": "user", "to": "api", "label": "HTTPS", "kind": "primary"},
    {"from": "api", "to": "db", "label": "SQL", "kind": "primary"}
  ],
  "sources": ["Source: cmd/api/main.go, deploy/api.yaml"]
}
```

Semantics are fixed, so readers learn them once:

- Edge `kind`: `primary` (the main request path, one per diagram), `secondary` (internal call or
  data access), `async` (queue, worker, polling), `event` (published message), `deploy` (build,
  deploy, replication), `problem` (a finding), `proposed` (target-state flow), `return` (sequence responses).
- Node `status`: `verified`, `inferred`, `proposed`, `deprecated`, `external`.
- Group `tone`: pick by zone, not decoration (for example blue = compute, green = data, violet = third party, amber = notes).

Write labels a reader can scan: node label = name (2 to 4 words), `sub` = technology and role,
edge label = protocol or verb (`HTTPS`, `publish`, `SQL`). The key and `sources` band are
generated under the content; never place nodes there.

### 5. Build and lint

```bash
python3 scripts/build_diagram.py specs/*.json --out diagrams --themes light,dark
```

| Exit | Meaning | Action |
| --- | --- | --- |
| 0 | clean | go to step 6 |
| 1 | layout issues listed | fix each with [references/layout-recipes.md](references/layout-recipes.md#fixing-lint-issues), rebuild |
| 2 | spec or logo errors listed with JSON paths | fix the spec (or prefetch logos), rebuild |
| 3 | no browser | SVG/HTML written; install Chromium or set `SCHEMATIC_CHROME`, rebuild |

Do not deliver while any lint issue remains. Do not hand-edit generated SVG; change the spec.
`--validate-only` checks a spec and its logos without rendering.

### 6. Inspect

Open the PNG (read it as an image) and walk [references/review-checklist.md](references/review-checklist.md).
The lint proves geometry; only you can judge whether the diagram answers the reader's question.

### 7. Deliver

Report each diagram's files and a one-line caption, plus any defaults you assumed and any
component marked `inferred`. Mention that the `.html` works offline and can be shared as one
file. For documents, embed the PNG (or SVG where supported); for papers and reports use
`"header": false` and `"background": "transparent"` and put the caption in the document.

## Style guide

[references/style-guide.md](references/style-guide.md) explains the visual system (paper, hairline
cards, captioned zones, thin connectors, colour only for meaning) and when to deviate. Read it
before changing tokens in `scripts/schematic/theme.py`; changing a token changes every diagram.

## Files

- `scripts/build_diagram.py`: CLI. Renders SVG, PNG and HTML and runs the lint.
- `scripts/fetch_logos.py`: list, search, prefetch, vendor and add logos.
- `scripts/schematic/`: renderer package (layout, routing, SVG, logos, viewer, lint).
- `assets/logo-index.json`: curated logo ids, pinned upstream sources and SHA-256 hashes (no image files).
- `assets/fonts/`: Geist and Geist Mono (SIL OFL 1.1), embedded in every SVG.
- `assets/viewer/`: HTML, CSS and JS of the interactive viewer.
- `assets/schema/diagram.schema.json`: JSON Schema for editor completion.
- `examples/`: architecture, sequence and ERD specs that build lint-clean.
