"""Pieces shared by every renderer: fonts, defs, header, legend and source band."""
from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

from . import theme as T
from .logos import LogoLibrary
from .text import esc, text_width

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"


@lru_cache(maxsize=1)
def font_css() -> str:
    faces = []
    for family, fn in (("SXSans", "Geist-Variable.woff2"), ("SXMono", "GeistMono-Variable.woff2")):
        p = FONT_DIR / fn
        if p.exists():
            uri = base64.b64encode(p.read_bytes()).decode()
            faces.append(f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{uri}) format('woff2');"
                         "font-weight:100 900;font-style:normal;}")
    return "".join(faces)


class Symbols:
    """Collects each logo once as a <symbol>; nodes reference it with <use>."""

    def __init__(self, lib: LogoLibrary) -> None:
        self.lib = lib
        self.used: dict[str, str] = {}

    def use(self, name: str, x: float, y: float, size: float) -> str:
        sid = "logo-" + self.lib.entry(name)["id"]
        if sid not in self.used:
            self.used[sid] = self.lib.data_uri(name)
        return f'<use href="#{sid}" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}"/>'

    def defs(self) -> str:
        return "".join(
            f'<symbol id="{sid}" viewBox="0 0 100 100"><image href="{uri}" width="100" height="100" '
            'preserveAspectRatio="xMidYMid meet"/></symbol>'
            for sid, uri in self.used.items()
        )


def defs(theme: str, embed_fonts: bool, symbols: Symbols) -> str:
    pal = T.PALETTES[theme]
    # Open chevrons, drawn with the edge colour; they stay crisp at any zoom.
    markers = "".join(
        f'<marker id="arr-{k}" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="8" markerHeight="8" '
        f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path d="M1.5,1.2 L8.6,5 L1.5,8.8" fill="none" '
        f'stroke="{v[theme]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>'
        for k, v in T.EDGE_KINDS.items()
    )
    fonts = font_css() if embed_fonts else ""
    shadow = (
        '<filter id="lift" x="-8%" y="-15%" width="116%" height="150%">'
        f'<feDropShadow dx="0" dy="1" stdDeviation="0.6" flood-color="#2b2418" flood-opacity="{pal["shadow"]}"/>'
        f'<feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#2b2418" flood-opacity="{pal["shadow"] * 0.9:.3f}"/>'
        "</filter>"
    )
    return (
        f"<defs><style>{fonts}text{{font-kerning:normal;font-feature-settings:'tnum' 0}}</style>"
        f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1" '
        f'fill="{pal["dots"]}"/></pattern>{shadow}{markers}{symbols.defs()}</defs>'
    )


def open_svg(width: float, height: float, content_h: float, title: str, theme: str, diagram_id: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}" font-family="{T.FONT_SANS}" data-content-h="{content_h:.0f}" '
        f'data-theme="{theme}" data-diagram="{esc(diagram_id)}" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title>"
    )


def background(kind: str, width: float, height: float, content_h: float, theme: str) -> str:
    pal = T.PALETTES[theme]
    if kind == "transparent":
        return ""
    out = f'<rect width="{width:.0f}" height="{height:.0f}" fill="{pal["paper"]}"/>'
    if kind == "dots":
        out += f'<rect width="{width:.0f}" height="{content_h:.0f}" fill="url(#dots)"/>'
    return out


def _kicker(number: str) -> str:
    return f"Fig. {number}" if number else ""


def header(number: str, title: str, subtitle: str, theme: str) -> str:
    pal = T.PALETTES[theme]
    y = 40
    out = ""
    if number:
        out += (f'<rect class="hdr" x="{T.MARGIN}" y="{y - 9}" width="14" height="2.5" rx="1.25" fill="{pal["accent"]}"/>'
                f'<text class="hdr" x="{T.MARGIN + 22}" y="{y - 5}" font-size="{T.KICKER_FS}" font-weight="500" '
                f'font-family="{T.FONT_MONO}" fill="{pal["accent"]}">{esc(_kicker(number))}</text>')
        y += 24
    else:
        y += 6
    out += (f'<text class="hdr" x="{T.MARGIN}" y="{y}" font-size="{T.TITLE_FS}" font-weight="650" fill="{pal["ink"]}" '
            f'letter-spacing="-0.35">{esc(title)}</text>')
    if subtitle:
        out += (f'<text class="hdr" x="{T.MARGIN}" y="{y + 23}" font-size="{T.SUBTITLE_FS}" '
                f'fill="{pal["muted"]}">{esc(subtitle)}</text>')
    return out


def header_width(number: str, title: str, subtitle: str) -> float:
    return max(text_width(title, T.TITLE_FS, 650), text_width(subtitle, T.SUBTITLE_FS),
               text_width(_kicker(number), T.KICKER_FS, mono=True) + 22) + 2 * T.MARGIN


def _legend_items(legend: dict, kinds: list[str], statuses: list[str], badges: bool) -> list[tuple[str, str, str]]:
    names = legend.get("names", {})
    items = [("status", k, names.get(k, T.STATUSES[k]["name"])) for k in statuses]
    items += [("edge", k, names.get(k, T.EDGE_KINDS[k]["name"])) for k in kinds]
    if badges:
        items.append(("badge", "ID", legend.get("badges", "finding / issue reference")))
    return items


_KEY_W = 44  # width reserved for the "Key" caption


def _item_w(text: str) -> float:
    return 34 + text_width(text, T.LEGEND_FS) + 22


def legend_height(legend: dict, kinds, statuses, badges, width: float, sources: list[str]) -> float:
    rows = _legend_rows(_legend_items(legend, kinds, statuses, badges), width)
    band = (18 + 22 * len(rows) + 4) if rows and legend.get("show", True) else 0
    return band + 15 * len(sources) + (22 if sources or band else 0)


def _legend_rows(items, width: float) -> list[list]:
    rows: list[list] = []
    x, limit = T.MARGIN + _KEY_W, width - T.MARGIN
    for it in items:
        w = _item_w(it[2])
        if not rows or x + w > limit:
            rows.append([])
            x = T.MARGIN + _KEY_W
        rows[-1].append((it, x))
        x += w
    return rows


def legend(legend_cfg: dict, kinds, statuses, badges, y0: float, width: float, theme: str, sources: list[str]) -> str:
    pal = T.PALETTES[theme]
    out = [f'<line x1="{T.MARGIN}" y1="{y0:.0f}" x2="{width - T.MARGIN:.0f}" y2="{y0:.0f}" stroke="{pal["rule"]}"/>']
    rows = _legend_rows(_legend_items(legend_cfg, kinds, statuses, badges), width) if legend_cfg.get("show", True) else []
    y = y0 + 18
    if rows:
        out.append(f'<g class="legend"><text x="{T.MARGIN}" y="{y + 14}" font-size="{T.LEGEND_FS}" font-weight="600" '
                   f'fill="{pal["faint"]}">Key</text>')
        for row in rows:
            for (kind, key, name), x in row:
                out.append(_swatch(kind, key, x, y, theme))
                out.append(f'<text x="{x + 32}" y="{y + 14}" font-size="{T.LEGEND_FS}" fill="{pal["muted"]}">{esc(name)}</text>')
            y += 22
        out.append("</g>")
        y += 4
    y += 16
    for s in sources:
        out.append(f'<text class="src" x="{T.MARGIN}" y="{y:.0f}" font-size="{T.SOURCE_FS}" fill="{pal["faint"]}">{esc(s)}</text>')
        y += 15
    return "".join(out)


def _swatch(kind: str, key: str, x: float, y: float, theme: str) -> str:
    pal = T.PALETTES[theme]
    if kind == "status":
        st = T.STATUSES[key]
        dash = f' stroke-dasharray="{st["dash"]}"' if st["dash"] else ""
        out = (f'<rect x="{x}" y="{y + 3}" width="24" height="15" rx="4" fill="{T.color(st["fill"], theme)}" '
               f'stroke="{T.color(st["stroke"], theme)}" stroke-width="1"{dash}/>')
        if st["bar"]:
            out += f'<rect x="{x + 2.5}" y="{y + 6}" width="2.5" height="9" rx="1.25" fill="{T.color(st["bar"], theme)}"/>'
        return out
    if kind == "edge":
        k = T.EDGE_KINDS[key]
        dash = f' stroke-dasharray="{k["dash"]}"' if k["dash"] else ""
        return (f'<line x1="{x}" y1="{y + 10.5}" x2="{x + 23}" y2="{y + 10.5}" stroke="{k[theme]}" '
                f'stroke-width="{k["width"]}" stroke-linecap="{k["cap"]}"{dash} marker-end="url(#arr-{key})"/>')
    col = T.SEVERITY["critical"]
    return (f'<rect x="{x}" y="{y + 3}" width="25" height="15" rx="4" fill="{pal["node"]}" stroke="{col}" stroke-width="1"/>'
            f'<text x="{x + 12.5}" y="{y + 13.8}" font-size="8.5" font-weight="600" font-family="{T.FONT_MONO}" '
            f'fill="{col}" text-anchor="middle">ID</text>')


def legend_width(legend_cfg: dict, kinds, statuses, badges) -> float:
    items = _legend_items(legend_cfg, kinds, statuses, badges)
    return T.MARGIN + _KEY_W + max((_item_w(i[2]) for i in items), default=0) + T.MARGIN


def rounded_path(pts: list[tuple[float, float]], r: float = 10) -> str:
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = max(abs(x1 - x0), abs(y1 - y0)), max(abs(x2 - x1), abs(y2 - y1))
        rr = min(r, l1 / 2, l2 / 2)
        sx, sy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        tx, ty = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        d.append(f"L{x1 - rr * sx:.1f},{y1 - rr * sy:.1f} Q{x1:.1f},{y1:.1f} {x1 + rr * tx:.1f},{y1 + rr * ty:.1f}")
    d.append(f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}")
    return " ".join(d)
