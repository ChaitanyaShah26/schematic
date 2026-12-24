# schematic

An Agent Skill that turns a short JSON spec into a calm, editorial
architecture, deployment, data-flow, sequence or ERD diagram with **official technology logos**,
and exports it three ways:

| File | What it is |
| --- | --- |
| `<id>.svg` | Self-contained vector (fonts and logos embedded). Drops into docs, wikis, Figma. |
| `<id>.png` | 2× raster rendered by headless Chromium. For slides, Word, chat. |
| `<id>.html` | One-file interactive viewer: pan/zoom, light/dark, click for details and evidence, filter connection types, search, export SVG/PNG, print to PDF. Works offline. |

The agent writes the spec; the renderer owns layout, typography, colour and routing; a headless
browser lint measures the real render and rejects overlaps, overflowing text and edges that cut
through boxes. Same spec, same picture, on every machine and with every agent.

![Web shop architecture example](gallery/01-web-app-architecture.png)

<table><tr>
<td><img src="gallery/02-checkout-sequence.png" alt="Sequence diagram example" width="420"></td>
<td><img src="gallery/03-order-data-model.png" alt="ERD example" width="420"></td>
</tr><tr>
<td colspan="2"><img src="gallery/01-web-app-architecture.dark.png" alt="Dark theme example"></td>
</tr></table>

Open [`gallery/01-web-app-architecture.html`](gallery/01-web-app-architecture.html) locally to try the viewer.

## Install

Any agent, with the open [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add ChaitanyaShah26/schematic
```

Or clone and run the installer (detects Claude Code, Cursor and OpenCode, plus the shared
`~/.agents/skills` folder read by Codex and other agents):

```bash
git clone https://github.com/ChaitanyaShah26/schematic && cd schematic
./scripts/install.sh                         # user scope, every detected agent
./scripts/install.sh --agent claude          # one agent
./scripts/install.sh --project .             # project scope
./scripts/install.sh --dest /path/to/skills  # any other agent's skills folder
```

| Agent | User scope | Project scope |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Cursor | `~/.cursor/skills/` | `.cursor/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| Codex and other `.agents`-aware agents | `~/.agents/skills/` | `.agents/skills/` |
| Any other Agent Skills client | `--dest <its skills folder>` | |
| Claude Code plugin | `/plugin marketplace add ChaitanyaShah26/schematic` then `/plugin install schematic@schematic-marketplace` | |
| Claude.ai | upload `dist/schematic.zip` (build it with `python3 scripts/package_skill.py`) | |

Agent folder conventions change; check your agent's documentation if a path does not load.

### Requirements

- Python 3.9 or newer (standard library only).
- A Chromium-family browser for PNG export and the lint: Chrome, Chromium, Edge, Brave, or
  `npx playwright install chromium`. Set `SCHEMATIC_CHROME=/path/to/browser` to pick one.
- Network access the first time a logo is used (see [Logos](#logos)).

## Use

Ask your agent, for example:

> Map this repository's runtime architecture as a schematic diagram: 8 to 12 components, the
> main request path, data stores and third-party services, with evidence for each component.

> Draw the checkout flow as a sequence diagram: browser, API, Redis cache-aside, Postgres, Stripe.

> Make a deployment diagram for this Terraform and Helm setup, light and dark.

If something the diagram needs is missing (which system, how deep, current or target state),
the agent asks once, with a proposed default for each question.

Or run the CLI yourself:

```bash
python3 skills/schematic/scripts/build_diagram.py my-diagram.json --out diagrams --themes light,dark
python3 skills/schematic/scripts/fetch_logos.py search temporal
```

## How it works

```
spec.json ──► validate ──► grid layout + orthogonal routing ──► SVG (light, dark)
                                                               ├─► PNG via headless Chromium
                                                               ├─► HTML viewer (both themes inline)
                                                               └─► lint in Chromium (real glyph boxes)
```

- **Grid layout.** Nodes sit in columns and rows; gaps grow automatically to fit nested zones,
  so they never collide.
- **Routing.** Orthogonal edges with rounded corners; multiple edges on one side are spread evenly;
  parallel channels are offset; `via`, `channel` and side hints handle the rest.
- **Fixed semantics.** Edge kinds (primary, async, event, problem, proposed...) and node statuses
  (verified, inferred, proposed, deprecated, external) always look the same, and the key is
  generated from what the diagram uses.

## Logos

The repository contains **no logo files**. `skills/schematic/assets/logo-index.json` maps about
150 brand ids and 65 generic glyphs (plus aliases) to pinned releases of devicon (MIT), Simple
Icons (CC0) and Lucide (ISC), each with a hash. A logo is downloaded the first time it is
used, verified, sanitised and cached in `~/.cache/schematic/logos`. Anything not curated can be
referenced directly (`si:temporal`, `devicon:denojs`), and vendor-only marks go into a project
folder. `fetch_logos.py prefetch` and `vendor` cover offline and air-gapped use. Details:
[references/logos.md](skills/schematic/references/logos.md).

## Repository layout

```
skills/schematic/      the skill (this folder is what gets installed)
  SKILL.md             instructions the agent loads
  references/          spec reference, style guide, layout recipes, logos, review checklist
  scripts/             build_diagram.py, fetch_logos.py, schematic/ renderer package
  assets/              fonts, logo index, viewer template, JSON Schema
  examples/            lint-clean example specs
gallery/               rendered examples (regenerate with the command in CONTRIBUTING.md)
tests/                 unit and integration tests
scripts/               install, validate and package tooling for this repository
.claude-plugin/        Claude Code plugin and marketplace manifests
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: [SECURITY.md](SECURITY.md).

## Licence

MIT for the code and documentation ([LICENSE](LICENSE)). Bundled fonts are under the SIL Open Font
License 1.1; logos are fetched from their upstream projects under those projects' licences. See
[NOTICE.md](NOTICE.md). Logos and trademarks belong to their owners and are used only to identify
the technology.
