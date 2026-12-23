# Style guide

The renderer enforces the house style. This file explains the reasoning so you can make the
choices the renderer leaves to you: what to show, how to group it and which semantics to apply.

## The look: quiet ink on paper

- **Paper, not a canvas.** A warm off-white page (deep graphite in dark mode). No grid; the
  optional `dots` background is a faint dot matrix for very large diagrams.
- **Hairline cards.** Components are white cards with a 1 px border and a soft two-layer lift.
  Logos sit on a borderless stone tile, so every mark gets the same quiet frame.
- **Captioned zones.** Groups are faint outlines whose caption sits on the top edge, like the
  legend of a form fieldset. Zones read as boundaries, not as coloured blocks.
- **Thin connectors.** 1.2 to 2 px lines with generous rounded corners and open chevrons.
  Labels are plain text on a paper halo, coloured like their line.
- **Colour only for meaning.** One signature accent (teal) marks the primary path. Every other
  colour encodes a kind of interaction, a status or a severity.
- **Editorial header.** A small `Fig. NN` kicker in the accent colour, a tight semibold title and
  a one-sentence takeaway.

## Principles

1. **One question per diagram.** The subtitle states the answer. If you need two sentences,
   you need two diagrams.
2. **One primary path.** Exactly one flow uses `primary` (teal). Everything else is quieter.
3. **Colour means something.** Line colour and pattern encode the kind of interaction; the card's
   left accent strip encodes status; the zone caption dot encodes the zone. Never colour for decoration.
4. **Real logos, consistently.** Every technology shows its official mark; the same product
   uses the same id in every diagram of a set.
5. **Evidence on the page.** `sources` says where the facts came from; `details.evidence` holds
   `path:line` references for the viewer.

## Typography

| Element | Size / weight | Font |
| --- | --- | --- |
| Kicker (`Fig. 01`) | 10.5 px / 500, accent | Geist Mono |
| Title | 21 px / 650, tight tracking | Geist |
| Subtitle | 13 px / 400, muted | Geist |
| Node label | 13 px / 600 | Geist |
| Node sub-line | 10.5 px / 400, muted | Geist |
| Node id, table fields | 9 to 10.5 px | Geist Mono |
| Edge labels | 10.5 px / 500, edge colour | Geist |
| Zone caption | 11.5 px / 600 | Geist |
| Key and sources | 10.5 / 10 px, muted | Geist |

Both fonts are embedded in every SVG (SIL OFL 1.1), so a diagram looks the same in any browser,
in Figma, and in the PNG.

## Colour and line semantics

Lines differ by pattern as well as colour, so diagrams still read in greyscale print and for
readers with colour-vision deficiencies.

| Edge kind | Colour | Line | Use for |
| --- | --- | --- | --- |
| `primary` | teal | solid, 2 px | the main request or data path |
| `secondary` | graphite | solid, thin | internal calls, data access |
| `async` | indigo | dashed | queues, workers, polling, schedulers |
| `event` | amber | dotted | published events or messages |
| `deploy` | stone | short dash | build, deploy, replication, backups |
| `problem` | red | solid, 2.2 px | a path with a documented finding |
| `proposed` | green | long dash | new flow in a target-state diagram |
| `return` | stone | dashed, thin | sequence responses |

| Node status | Card | Use for |
| --- | --- | --- |
| `verified` | plain card | confirmed in code or runtime |
| `inferred` | dashed border, no lift | assumed, not observable |
| `proposed` | green accent strip | exists only in the target state |
| `deprecated` | dotted border, faded, stone strip | removed or being retired |
| `external` | indigo accent strip | third-party or other-team system |

Zone tones set the caption dot and the outline: `blue`/`indigo` for compute, `green`/`teal` for
data, `violet` for third parties, `amber` for notes and callouts, `rose` for risk zones, `slate`
for neutral boundaries (network, account, region). Finding badges are outlined tags in the
severity colour (`critical`, `high`, `medium`, `low`, `info`, `target`).

## Density

- 6 to 14 nodes. Above that, split into an overview and drill-downs.
- Edge labels: 1 to 3 words. Put explanations in `details` or a `note`.
- Node sub-lines: one line where possible; the renderer wraps, but two-line sub-lines make rows tall.
- At most two nesting levels of groups in one diagram (for example cluster > namespace).

## Reading direction

Left to right for request and data flows (caller on the left), top to bottom for layers
(clients top, storage bottom). Keep the primary path on one row when you can; route secondary
edges around it.

## Current versus target state

Draw them as separate diagrams with the same ids and positions. In the target diagram, mark new
components `proposed`, retired ones `deprecated`, and new flows `proposed`. Readers can then flip
between the two files and see only what changed.

## Figures for papers and reports

Set `"header": false` (the caption belongs in the document), `"background": "transparent"` and
build with `--transparent`. Keep the key unless the caption explains every encoding.

## Dark theme

`--themes light,dark` writes `<id>.dark.svg/png`. The viewer always contains both. Logo tiles
stay light in dark mode so single-colour black marks remain visible.

## Changing the style

Tokens live in `scripts/schematic/theme.py`. A team that needs its own brand colours should fork
the tokens rather than override them per diagram; per-diagram colour breaks the shared meaning.
