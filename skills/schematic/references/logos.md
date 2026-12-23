# Logos

The skill ships **no logo files**. It ships one index, `assets/logo-index.json`, that maps about
150 brand ids and 65 generic glyph ids (plus aliases) to a pinned upstream file and that file's
SHA-256. The repository stays small and never grows as people add technologies.

## How a logo is resolved

For each `icon` value the renderer tries, in order:

1. **Project folders** listed in the spec's `logo_dirs`: `<id>.svg`, optionally described by a
   `catalog.json`. Use this for vendor packs, internal products and anything you must pin offline.
2. **The curated index**: an id or alias such as `postgresql`, `postgres`, `k8s`, `redis`.
3. **An upstream reference** for anything not curated:
   - `si:<slug>`: a [Simple Icons](https://simpleicons.org) mark, filled with its brand colour.
   - `devicon:<name>` or `devicon:<name>:<variant>`: a [devicon](https://devicon.dev) mark
     (`original` by default; `plain`, `line`, `wordmark` where upstream has them).
   - `lucide:<name>`: a neutral [Lucide](https://lucide.dev) glyph.

Curated and upstream logos are downloaded once from jsDelivr at the pinned release, sanitised and
cached at `~/.cache/schematic/logos` (override with `SCHEMATIC_LOGO_CACHE`; respects
`XDG_CACHE_HOME`). Curated files are checked against the recorded SHA-256 on download and on every
read from the cache; a mismatch is an error, never a silent substitute. Upstream references are
pinned by version but not hash-checked, so curate or vendor the ones a team depends on.

| Source | Pinned version | Licence of the SVG files | Used for |
| --- | --- | --- | --- |
| [devicon](https://github.com/devicons/devicon) | 2.18.0 | MIT | full-colour "original" marks (first choice) |
| [Simple Icons](https://github.com/simple-icons/simple-icons) | 16.41.0 | CC0-1.0 | single-colour marks in the brand colour |
| [Lucide](https://github.com/lucide-icons/lucide) | 1.94.0 | ISC | generic concept glyphs (user, database, queue...) |

## Commands

```bash
python3 scripts/fetch_logos.py list                    # curated ids and aliases
python3 scripts/fetch_logos.py search keycloak         # curated + upstream matches with the exact icon value to use
python3 scripts/fetch_logos.py prefetch specs/*.json   # download what the specs need (do this before going offline)
python3 scripts/fetch_logos.py vendor specs/*.json --dir logos   # copy those logos into a project folder
python3 scripts/fetch_logos.py add acme-pay --file brand/acme.svg --license "Acme brand terms" \
        --source-url https://acme.example/brand --title "Acme Pay" --dir logos
```

Offline or air-gapped: run `prefetch` once while online, or `vendor` the logos into the project
and commit that folder with the project (not with this skill). `SCHEMATIC_OFFLINE=1` forbids
network access and fails with a clear message if something is missing.

## Choosing an id

1. Run `search <term>`. Use the curated id when one exists.
2. Otherwise use the upstream reference it prints (`si:temporal`, `devicon:denojs`).
3. Vendor-only marks (cloud service icon packs, internal products): download the vendor's pack,
   then `add` the file to a project folder so its licence is recorded next to it.
4. No official mark anywhere: use a generic glyph and add a `sources` line saying so.

## Consistency rules

- One technology, one id, in every diagram of a set. A product never appears as a generic glyph in
  one diagram and as its logo in another.
- Product servers versus their parts: the PostgreSQL server gets `postgresql`; an individual table
  gets `table`. Do the same for buckets (`storage`), topics (`queue`) and jobs (`job`, `cron`).
- Generic glyphs are for concepts (`user`, `browser`, `queue`, `cache`, `webhook`) and for products
  without an official mark.
- Never redraw, recolour or stretch a brand mark. The renderer fits each logo into a square tile
  and preserves its aspect ratio.

## Maintainers: curating a logo

```bash
python3 scripts/fetch_logos.py index-add temporal --simple-icons temporal --title Temporal
python3 scripts/fetch_logos.py index-add deno --devicon denojs --title Deno --alias denojs
python3 scripts/fetch_logos.py verify      # re-download every curated logo and check its hash
```

`index-add` downloads the file, rejects it if it cannot be sanitised, records its SHA-256 and, for
Simple Icons, the brand colour. Bumping a pinned version means running `index-add` again for the
affected entries (or editing `pins` and re-recording hashes), then `verify`.

## Trademarks and safety

Trademarks remain the property of their owners. Logos identify the technology and imply no
endorsement. Some vendors publish brand guidelines; follow them when you publish diagrams.

`sanitise_svg` strips comments, scripts, `foreignObject`, event handlers and external references,
and rejects files without a `viewBox`. Only add SVG files from sources you trust.
