# Review checklist

Run after the build prints `OK`. Open the PNG as an image and answer each question.

## Message

- [ ] The subtitle states the takeaway in one sentence, and the diagram supports it at a glance.
- [ ] Exactly one `primary` path, and it is the path the subtitle talks about.
- [ ] Nothing on the page is unexplained: every colour and line style appears in the legend.

## Truth

- [ ] Every component and connection traces to code, config, runtime evidence or the user's words.
- [ ] Assumptions are `status: "inferred"`; nothing is invented (versions, replica counts, vendors).
- [ ] `sources` names where the facts came from.
- [ ] No secrets, hostnames of private systems, credentials or personal data in labels or details.

## Logos

- [ ] Every technology with an official mark shows it; generic glyphs only for concepts.
- [ ] The same technology uses the same id across the whole set.
- [ ] Any glyph standing in for a product is disclosed in `sources`.

## Layout

- [ ] Reads left to right (flows) or top to bottom (layers) without backtracking.
- [ ] No label is ambiguous about which edge it belongs to.
- [ ] Groups contain exactly their members; nesting is at most two levels.
- [ ] Dark PNG (if built) is as readable as the light one.

## Set consistency (multi-diagram)

- [ ] Numbering is sequential; titles follow one pattern ("Area: view").
- [ ] Shared components keep id, label and logo in every diagram.
- [ ] Current and target diagrams keep positions of unchanged components.
