"""Assemble the single-file interactive HTML viewer for one diagram."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import __version__
from . import theme as T
from .svg_common import font_css
from .text import esc

VIEWER_DIR = Path(__file__).resolve().parents[2] / "assets" / "viewer"


def _fill(template: str, values: dict[str, str]) -> str:
    """Single-pass placeholder substitution, so inserted content is never re-scanned."""
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: values[m.group(1)], template)


def build_viewer(diagram_id: str, title: str, subtitle: str, svg_light: str, svg_dark: str, data: dict,
                 footer: str = "") -> str:
    patterns = {k: "dotted" if v["cap"] == "round" and v["dash"] else ("dashed" if v["dash"] else "solid")
                for k, v in T.EDGE_KINDS.items()}
    data = dict(data, id=diagram_id, colors={k: v["light"] for k, v in T.EDGE_KINDS.items()}, patterns=patterns)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return _fill((VIEWER_DIR / "viewer.html").read_text(encoding="utf-8"), {
        "VERSION": __version__,
        "ID": esc(diagram_id),
        "TITLE": esc(title),
        "SUBTITLE": esc(subtitle),
        "FONTS": font_css(),
        "CSS": (VIEWER_DIR / "viewer.css").read_text(encoding="utf-8"),
        "JS": (VIEWER_DIR / "viewer.js").read_text(encoding="utf-8"),
        "SVG_LIGHT": svg_light,
        "SVG_DARK": svg_dark,
        "DATA": payload,
        "FOOTER": esc(footer or "Drag to pan · scroll to zoom · click a component for details · press ? for shortcuts"),
    })
