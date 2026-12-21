"""Render a laid-out graph diagram (architecture, deployment, data flow, ERD) to SVG."""
from __future__ import annotations

import json

from . import svg_common as C
from . import theme as T
from .layout import GROUP_BAND, content_bounds, label_box
from .logos import LogoLibrary
from .model import Diagram, Edge, Group, Node
from .text import esc, text_width


def _used(d: Diagram) -> tuple[list[str], list[str], bool]:
    lg = d.legend or {}
    kinds = [k for k in T.EDGE_KINDS if any(e.kind == k for e in d.edges)]
    stats = [k for k in T.STATUSES if any(n.status == k and n.kind != "note" for n in d.nodes)]
    if stats == ["verified"]:
        stats = []  # a single status carries no information
    if isinstance(lg.get("edges"), list):
        kinds = lg["edges"]
    if isinstance(lg.get("statuses"), list):
        stats = lg["statuses"]
    badges = lg.get("show_badges", any(n.badge for n in d.nodes))
    return kinds, stats, bool(badges)


def _tooltip(n: Node) -> str:
    parts = [n.label.replace("\n", " ")]
    if n.sub:
        parts.append(n.sub.replace("\n", " "))
    if n.details.get("description"):
        parts.append(n.details["description"])
    return f"<title>{esc(' — '.join(parts))}</title>"


class GraphRenderer:
    def __init__(self, d: Diagram, lib: LogoLibrary, theme: str, embed_fonts: bool = True) -> None:
        self.d, self.theme, self.pal = d, theme, T.PALETTES[theme]
        self.sym = C.Symbols(lib)
        self.embed_fonts = embed_fonts

    def size(self) -> tuple[float, float, float]:
        d = self.d
        kinds, stats, badges = _used(d)
        cw, ch = content_bounds(d)
        width = max(cw, C.header_width(d.number, d.title, d.subtitle) if d.header else 0, d.width or 0,
                    C.legend_width(d.legend, kinds, stats, badges))
        total = ch + C.legend_height(d.legend, kinds, stats, badges, width, d.sources)
        return width, ch, total

    def render(self) -> str:
        d = self.d
        width, ch, total = self.size()
        kinds, stats, badges = _used(d)
        body = [C.background(d.background, width, total, ch, self.theme)]
        if d.header:
            body.append(C.header(d.number, d.title, d.subtitle, self.theme))
        body += [self._group(g) for g in d.groups]
        body += [self._edge(e) for e in d.edges]
        body += [self._node(n) for n in d.nodes]
        body += [self._edge_label(e) for e in d.edges if e.label]
        body.append(C.legend(d.legend, kinds, stats, badges, ch, width, self.theme, d.sources))
        title = f"Fig. {d.number} · {d.title}" if d.number else d.title
        return "".join([
            C.open_svg(width, total, ch, title, self.theme, d.id),
            C.defs(self.theme, self.embed_fonts, self.sym), *body, "</svg>",
        ])

    def data(self) -> dict:
        """Metadata for the interactive viewer (details panel, search, focus)."""
        return {
            "nodes": [{"id": n.id, "label": n.label, "sub": n.sub, "kind": n.kind, "status": n.status,
                       "icon": self.sym.lib.title(n.icon) if n.icon else "", "badge": n.badge,
                       "details": n.details} for n in self.d.nodes if n.kind != "note"],
            "edges": [{"i": e.index, "from": e.src, "to": e.dst, "label": e.label, "kind": e.kind,
                       "details": e.details} for e in self.d.edges],
            "groups": [{"id": g.id, "label": g.label, "members": g.members} for g in self.d.groups],
            "kinds": {k: T.EDGE_KINDS[k]["name"] for k in T.EDGE_KINDS},
        }

    # ------------------------------------------------------------------ pieces
    def _parent_fill(self, g: Group) -> str:
        for h in self.d.groups:
            if g.id in h.members:
                return T.TONES[h.tone][self.theme][0]
        return self.pal["paper"] if self.d.background != "transparent" else self.pal["node"]

    def _group(self, g: Group) -> str:
        fill, stroke, dot = T.TONES[g.tone][self.theme]
        dash = ' stroke-dasharray="6 4"' if g.status in ("proposed", "inferred") else ""
        out = [f'<g class="group" data-id="{esc(g.id)}" data-box="{g.x:.1f},{g.y:.1f},{g.w:.1f},{g.h:.1f}">',
               f'<rect x="{g.x:.1f}" y="{g.y:.1f}" width="{g.w:.1f}" height="{g.h:.1f}" rx="{T.GROUP_RX}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="1"{dash}/>']
        # Caption sits on the top outline, like a fieldset legend.
        lead = 18 if g.icon else 11
        cap_w = lead + text_width(g.label, T.GROUP_FS, 600) + 14
        cx = g.x + 14
        out.append(f'<rect x="{cx:.1f}" y="{g.y - 10:.1f}" width="{cap_w:.1f}" height="20" rx="10" '
                   f'fill="{self._parent_fill(g)}"/>')
        if g.icon:
            out.append(self.sym.use(g.icon, cx + 5, g.y - 7, 14))
        else:
            out.append(f'<circle cx="{cx + 9:.1f}" cy="{g.y:.1f}" r="3.5" fill="{dot}"/>')
        out.append(f'<text class="glabel" x="{cx + 6 + lead:.1f}" y="{g.y + 4:.1f}" font-size="{T.GROUP_FS}" '
                   f'font-weight="600" fill="{self.pal["ink"]}">{esc(g.label)}</text>')
        out.append("</g>")
        return "".join(out)

    def _card(self, n: Node, st: dict, rx: float = T.NODE_RX) -> str:
        fill, stroke = T.color(st["fill"], self.theme), T.color(st["stroke"], self.theme)
        dash = f' stroke-dasharray="{st["dash"]}"' if st["dash"] else ""
        lift = ' filter="url(#lift)"' if self.pal["shadow"] and n.status not in ("deprecated", "inferred") else ""
        out = (f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" rx="{rx}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="1"{dash}{lift}/>')
        if st.get("bar"):
            out += (f'<rect x="{n.x + 4:.1f}" y="{n.y + 10:.1f}" width="2.5" height="{max(8, n.h - 20):.1f}" rx="1.25" '
                    f'fill="{T.color(st["bar"], self.theme)}"/>')
        return out

    def _node(self, n: Node) -> str:
        if n.kind == "table":
            return self._table(n)
        if n.kind == "note":
            return self._note(n)
        st = T.STATUSES[n.status]
        op = ' opacity="0.72"' if n.status == "deprecated" else ""
        out = [f'<g class="node" id="n-{esc(n.id)}" data-id="{esc(n.id)}" data-kind="box" '
               f'data-box="{n.x:.1f},{n.y:.1f},{n.w:.1f},{n.h:.1f}"{op}>{_tooltip(n)}', self._card(n, st)]
        tx = n.x + 14
        if n.icon:
            ty = n.cy - T.TILE / 2
            out.append(f'<rect x="{n.x + 12:.1f}" y="{ty:.1f}" width="{T.TILE}" height="{T.TILE}" rx="8" '
                       f'fill="{self.pal["tile"]}"/>')
            out.append(self.sym.use(n.icon, n.x + 17, ty + 5, T.TILE - 10))
            tx = n.x + 12 + T.TILE + 10
        block = (len(n.title_lines) * T.NODE_TITLE_LH + len(n.sub_lines) * T.NODE_SUB_LH
                 + (T.NODE_ID_LH if n.show_id else 0))
        y = n.cy - block / 2 + 12
        for ln in n.title_lines:
            out.append(f'<text class="t" x="{tx:.1f}" y="{y:.1f}" font-size="{T.NODE_TITLE_FS}" font-weight="600" '
                       f'fill="{self.pal["ink"]}" letter-spacing="-0.1">{esc(ln)}</text>')
            y += T.NODE_TITLE_LH
        for ln in n.sub_lines:
            out.append(f'<text class="t" x="{tx:.1f}" y="{y - 1.5:.1f}" font-size="{T.NODE_SUB_FS}" '
                       f'fill="{self.pal["muted"]}">{esc(ln)}</text>')
            y += T.NODE_SUB_LH
        if n.show_id:
            out.append(f'<text class="t" x="{tx:.1f}" y="{y - 0.5:.1f}" font-size="{T.NODE_ID_FS}" font-family="{T.FONT_MONO}" '
                       f'fill="{self.pal["faint"]}">{esc(n.tag or n.id)}</text>')
        out.append(self._badge(n))
        out.append("</g>")
        return "".join(out)

    def _badge(self, n: Node) -> str:
        if not n.badge:
            return ""
        col = T.SEVERITY[n.badge_tone]
        bw = 6.0 * len(n.badge) + 22
        bx = n.x + n.w - bw - 10
        return (f'<g class="badge" data-box="{bx:.1f},{n.y - 9:.1f},{bw:.1f},18"><rect x="{bx:.1f}" y="{n.y - 9:.1f}" '
                f'width="{bw:.1f}" height="18" rx="5" fill="{self.pal["node"]}" stroke="{col}" stroke-width="1"/>'
                f'<circle cx="{bx + 7:.1f}" cy="{n.y:.1f}" r="2.2" fill="{col}"/>'
                f'<text x="{bx + bw / 2 + 3:.1f}" y="{n.y + 3.6:.1f}" font-size="9.5" font-weight="600" '
                f'font-family="{T.FONT_MONO}" fill="{col}" text-anchor="middle">{esc(n.badge)}</text></g>')

    def _table(self, n: Node) -> str:
        st = T.STATUSES[n.status]
        stroke = T.color(st["stroke"], self.theme)
        head = T.TONES["slate"][self.theme][0]
        rx = T.NODE_RX
        out = [f'<g class="node" id="n-{esc(n.id)}" data-id="{esc(n.id)}" data-kind="table" '
               f'data-box="{n.x:.1f},{n.y:.1f},{n.w:.1f},{n.h:.1f}">{_tooltip(n)}', self._card(n, st),
               f'<path d="M{n.x + 0.5:.1f},{n.y + 36:.1f} V{n.y + rx:.1f} Q{n.x + 0.5:.1f},{n.y + 0.5:.1f} {n.x + rx:.1f},{n.y + 0.5:.1f} '
               f'H{n.x + n.w - rx:.1f} Q{n.x + n.w - 0.5:.1f},{n.y + 0.5:.1f} {n.x + n.w - 0.5:.1f},{n.y + rx:.1f} V{n.y + 36:.1f} Z" '
               f'fill="{head}"/>',
               f'<line x1="{n.x:.1f}" y1="{n.y + 36:.1f}" x2="{n.x + n.w:.1f}" y2="{n.y + 36:.1f}" stroke="{stroke}"/>']
        out.append(self.sym.use(n.icon or "table", n.x + 12, n.y + 10, 16))
        out.append(f'<text class="t" x="{n.x + 36:.1f}" y="{n.y + 23:.1f}" font-size="{T.NODE_TITLE_FS}" font-weight="650" '
                   f'fill="{self.pal["ink"]}">{esc(n.label)}</text>')
        y = n.y + 36 + 17
        for i, f in enumerate(n.fields):
            key = str(f.get("key", "")).upper()
            if i % 2 == 1:
                out.append(f'<rect x="{n.x + 1:.1f}" y="{y - 15:.1f}" width="{n.w - 2:.1f}" height="17" '
                           f'fill="{head}" fill-opacity="0.55"/>')
            name_col = self.pal["accent"] if key == "PK" else self.pal["ink"]
            out.append(f'<text class="t" x="{n.x + 12:.1f}" y="{y - 4:.1f}" font-size="10.5" font-family="{T.FONT_MONO}" '
                       f'fill="{name_col}" font-weight="{600 if key == "PK" else 400}">{esc(f.get("name", ""))}</text>')
            right = n.x + n.w - 12
            if key:
                out.append(f'<text class="t" x="{right:.1f}" y="{y - 4:.1f}" font-size="9" font-weight="600" '
                           f'font-family="{T.FONT_MONO}" fill="{self.pal["accent"]}" text-anchor="end">{esc(key)}</text>')
                right -= 26
            out.append(f'<text class="t" x="{right:.1f}" y="{y - 4:.1f}" font-size="10" font-family="{T.FONT_MONO}" '
                       f'fill="{self.pal["faint"]}" text-anchor="end">{esc(f.get("type", ""))}</text>')
            y += 17
        out.append(self._badge(n))
        out.append("</g>")
        return "".join(out)

    def _note(self, n: Node) -> str:
        fill, stroke, dot = T.TONES[n.tone][self.theme]
        out = [f'<g class="node note" id="n-{esc(n.id)}" data-id="{esc(n.id)}" data-kind="note" '
               f'data-box="{n.x:.1f},{n.y:.1f},{n.w:.1f},{n.h:.1f}">',
               f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" rx="{T.NODE_RX}" fill="{fill}" '
               f'stroke="{stroke}" stroke-width="1"/>',
               f'<rect x="{n.x + 4:.1f}" y="{n.y + 12:.1f}" width="2.5" height="{max(8, n.h - 24):.1f}" rx="1.25" fill="{dot}"/>']
        y = n.y + 24
        for ln in n.title_lines:
            out.append(f'<text class="t" x="{n.x + 16:.1f}" y="{y:.1f}" font-size="13" font-weight="650" '
                       f'fill="{self.pal["ink"]}">{esc(ln)}</text>')
            y += 16
        y += 4
        for ln in n.sub_lines:
            bold = ln.startswith("**") and ln.endswith("**")
            out.append(f'<text class="t" x="{n.x + 16:.1f}" y="{y:.1f}" font-size="11.5" font-weight="{600 if bold else 400}" '
                       f'fill="{self.pal["ink" if bold else "muted"]}" xml:space="preserve">{esc(ln.strip("*") if bold else ln)}</text>')
            y += 17
        out.append("</g>")
        return "".join(out)

    def _edge(self, e: Edge) -> str:
        k = T.EDGE_KINDS[e.kind]
        dash = f' stroke-dasharray="{k["dash"]}"' if k["dash"] else ""
        mk = "" if e.arrow == "none" else f' marker-end="url(#arr-{e.kind})"'
        if e.arrow == "both":
            mk += f' marker-start="url(#arr-{e.kind})"'
        pts = ";".join(f"{x:.1f},{y:.1f}" for x, y in e.points)
        return (f'<path class="edge" data-i="{e.index}" data-src="{esc(e.src)}" data-dst="{esc(e.dst)}" '
                f'data-kind="{e.kind}" data-pts="{pts}" d="{C.rounded_path(e.points)}" fill="none" '
                f'stroke="{k[self.theme]}" stroke-width="{k["width"]}" stroke-linecap="{k["cap"]}" '
                f'stroke-linejoin="round"{dash}{mk}/>')

    def _edge_label(self, e: Edge) -> str:
        k = T.EDGE_KINDS[e.kind]
        x, y, w, h = label_box(e)
        col = k[self.theme] if e.kind not in ("secondary", "deploy", "return") else self.pal["muted"]
        out = [f'<g class="elabel" data-i="{e.index}" data-kind="{e.kind}" data-box="{x:.1f},{y:.1f},{w:.1f},{h:.1f}">',
               f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="{self.pal["label_bg"]}" '
               f'fill-opacity="0.96"/>']
        for j, ln in enumerate(e.label.split("\n")):
            out.append(f'<text x="{x + w / 2:.1f}" y="{y + 13 + j * 14:.1f}" font-size="{T.EDGE_FS}" font-weight="{T.EDGE_FW}" '
                       f'fill="{col}" text-anchor="middle">{esc(ln)}</text>')
        out.append("</g>")
        return "".join(out)


def viewer_data_json(r: GraphRenderer) -> str:
    return json.dumps(r.data(), ensure_ascii=False)


__all__ = ["GraphRenderer", "GROUP_BAND"]
