# Contributing

Thanks for helping. Issues and pull requests are welcome.

## Setup

```bash
python3 --version          # 3.9+
python3 -m unittest discover -s tests -v
python3 scripts/validate_skill.py
```

PNG export and the layout lint need a Chromium-family browser (see README). Tests that need one
are skipped when none is found; CI always runs them. The first run downloads the logos the
examples use into `~/.cache/schematic/logos`.

## Where things go

| Change | Edit |
| --- | --- |
| Agent instructions | `skills/schematic/SKILL.md` (keep under 500 lines; put detail in `references/`) |
| Visual tokens (colours, sizes) | `scripts/schematic/theme.py` only. A token change affects every diagram; include before/after PNGs in the PR. |
| Layout or routing | `scripts/schematic/layout.py`, with a test or an example that shows the case |
| New lint rule | `scripts/schematic/lint.py`, plus a row in `references/layout-recipes.md#fixing-lint-issues` |
| Viewer behaviour | `assets/viewer/viewer.{html,css,js}` (no external requests, no frameworks) |
| New curated logo | `python3 skills/schematic/scripts/fetch_logos.py index-add ...` (records source, pin and SHA-256 in `assets/logo-index.json`). Never commit SVG logo files. |

## Rules

- No runtime dependencies beyond the Python standard library and a browser.
- Generated files must stay self-contained: no network requests from SVG or HTML.
- Every example in `examples/` must build lint-clean.
- Examples and docs use fictional systems only. Do not add organisation names, internal hostnames,
  credentials or personal data.
- Logos are never stored in the repository. Curated entries point at pinned upstream releases
  whose licence allows use, with a SHA-256 in `assets/logo-index.json`.

## Regenerate the gallery

```bash
python3 skills/schematic/scripts/build_diagram.py skills/schematic/examples/*.json --out gallery --themes light,dark
```

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `refactor:`,
`test:`, `chore:`, `ci:`. Add a line under "Unreleased" in `CHANGELOG.md`.
