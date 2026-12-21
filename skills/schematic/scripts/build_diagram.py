#!/usr/bin/env python3
"""Build diagrams from JSON/YAML specs: SVG + PNG + interactive HTML, then lint the layout.

Usage:
  python3 scripts/build_diagram.py SPEC [SPEC ...] [--out DIR] [--formats svg,png,html]
                                   [--themes light,dark] [--scale 2] [--transparent]
                                   [--no-lint] [--validate-only]

Outputs per spec (file names come from the spec "id"):
  <id>.svg / <id>.png            light theme (always)
  <id>.dark.svg / <id>.dark.png  when --themes includes dark
  <id>.html                      single-file viewer with both themes, pan/zoom, details, export, print

Exit codes: 0 clean, 1 lint issues (files are still written so you can look),
2 spec errors, 3 browser missing (SVG/HTML written, PNG and lint skipped).
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schematic import chrome  # noqa: E402
from schematic.layout import layout  # noqa: E402
from schematic.lint import lint_svg  # noqa: E402
from schematic.logos import LogoError, LogoLibrary  # noqa: E402
from schematic.model import SpecError, load_spec, parse_graph  # noqa: E402
from schematic.svg_graph import GraphRenderer  # noqa: E402
from schematic.svg_sequence import SequenceRenderer, parse_sequence  # noqa: E402
from schematic.viewer import build_viewer  # noqa: E402


def make_renderers(spec_path: Path):
    spec = load_spec(spec_path)
    base = spec_path.resolve().parent
    kind = spec.get("type", "graph")
    if kind == "sequence":
        model = parse_sequence(spec, base)
        lib = LogoLibrary([base / d for d in model.logo_dirs])
        make = lambda theme, fonts=True: SequenceRenderer(model, lib, theme, fonts)  # noqa: E731
    elif kind == "graph":
        model = parse_graph(spec, base)
        lib = LogoLibrary([base / d for d in model.logo_dirs])
        layout(model)
        make = lambda theme, fonts=True: GraphRenderer(model, lib, theme, fonts)  # noqa: E731
    else:
        raise SpecError([f"$.type: '{kind}' must be graph or sequence"])
    _check_logos(spec, lib)
    return model, make


def _check_logos(spec: dict, lib: LogoLibrary) -> None:
    probs = []
    items = spec.get("nodes", []) + spec.get("groups", []) + spec.get("participants", [])
    for item in items:
        if item.get("icon"):
            try:
                lib.check(item["icon"])
            except LogoError as exc:
                probs.append(f"{item.get('id', '?')}: {exc}")
    if probs:
        raise SpecError(probs)


def _size(svg: str) -> tuple[int, int]:
    import re
    m = re.search(r'width="(\d+)" height="(\d+)"', svg[:600])
    return int(m.group(1)), int(m.group(2))


def build(spec_path: Path, out: Path, formats: set[str], themes: list[str], scale: float, transparent: bool,
          lint: bool) -> int:
    model, make = make_renderers(spec_path)
    out.mkdir(parents=True, exist_ok=True)
    svgs = {t: make(t).render() for t in ("light", "dark")}
    written = []
    for t in themes:
        suffix = "" if t == "light" else f".{t}"
        if "svg" in formats:
            (out / f"{model.id}{suffix}.svg").write_text(svgs[t], encoding="utf-8")
            written.append(f"{model.id}{suffix}.svg")
    if "html" in formats:
        viewer_r = {t: make(t, False) for t in ("light", "dark")}
        light, dark = viewer_r["light"].render(), viewer_r["dark"].render()
        title = f"Fig. {model.number} · {model.title}" if model.number else model.title
        html = build_viewer(model.id, title, model.subtitle, light, dark, viewer_r["light"].data())
        (out / f"{model.id}.html").write_text(html, encoding="utf-8")
        written.append(f"{model.id}.html")
    status = 0
    try:
        if "png" in formats:
            for t in themes:
                suffix = "" if t == "light" else f".{t}"
                with tempfile.TemporaryDirectory() as tmp:
                    src = Path(tmp) / "d.svg"
                    src.write_text(svgs[t], encoding="utf-8")
                    w, h = _size(svgs[t])
                    chrome.screenshot(src, out / f"{model.id}{suffix}.png", w, h, scale, transparent)
                written.append(f"{model.id}{suffix}.png")
        if lint:
            issues = lint_svg(svgs["light"])
            if issues:
                status = 1
                print(f"{model.id}: {len(issues)} layout issue(s)")
                for it in issues:
                    print("    " + it)
    except chrome.BrowserNotFound as exc:
        print(f"{model.id}: {exc}", file=sys.stderr)
        status = 3
    print(f"{model.id}: {'OK' if status == 0 else 'see above'}  ->  " + ", ".join(written))
    return status


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("specs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, default=None, help="output directory (default: next to each spec)")
    ap.add_argument("--formats", default="svg,png,html")
    ap.add_argument("--themes", default="light")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG device scale factor")
    ap.add_argument("--transparent", action="store_true", help="transparent PNG background (use background: transparent)")
    ap.add_argument("--no-lint", action="store_true")
    ap.add_argument("--validate-only", action="store_true", help="check specs and logos without rendering")
    a = ap.parse_args(argv)
    formats = {f.strip() for f in a.formats.split(",") if f.strip()}
    themes = [t.strip() for t in a.themes.split(",") if t.strip()]
    worst = 0
    for spec in a.specs:
        try:
            if a.validate_only:
                make_renderers(spec)
                print(f"{spec}: spec OK")
                continue
            worst = max(worst, build(spec, a.out or spec.resolve().parent, formats, themes, a.scale,
                                     a.transparent, not a.no_lint))
        except SpecError as exc:
            print(f"{spec}: {len(exc.problems)} spec error(s)")
            for p in exc.problems:
                print("    " + p)
            worst = max(worst, 2)
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
