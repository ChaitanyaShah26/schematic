"""Sequence diagrams: participants with logos, ordered messages, notes, frames."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import svg_common as C
from . import theme as T
from .logos import LogoLibrary
from .model import ID_RE, SpecError
from .text import esc, text_width, wrap

HEAD_H, MSG_H, SELF_H, DIV_H, FRAME_TOP, FRAME_BOTTOM = 56, 42, 50, 34, 30, 12


@dataclass
class Participant:
    id: str
    label: str
    sub: str = ""
    icon: str | None = None
    status: str = "verified"
    details: dict = field(default_factory=dict)
    x: float = 0  # lifeline centre


@dataclass
class Sequence:
    id: str
    title: str
    number: str = ""
    subtitle: str = ""
    header: bool = True
    background: str = "paper"
    numbered: bool = True
    col_width: float = 200
    participants: list[Participant] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    legend: dict = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    logo_dirs: list[str] = field(default_factory=list)
    base_dir: Path = field(default_factory=Path.cwd)


def parse_sequence(spec: dict, base_dir: Path) -> Sequence:
    probs: list[str] = []
    s = Sequence(id=str(spec.get("id", "")), title=str(spec.get("title", "")), number=str(spec.get("number", "")),
                 subtitle=spec.get("subtitle", ""), header=spec.get("header", True), background=spec.get("background", "paper"),
                 numbered=spec.get("numbered", True), col_width=float(spec.get("layout", {}).get("col_width", 200)),
                 legend=spec.get("legend", {}), sources=list(spec.get("sources", [])),
                 logo_dirs=list(spec.get("logo_dirs", [])), base_dir=base_dir)
    if not s.id or not ID_RE.match(s.id):
        probs.append("$.id: required, letters/digits/._:- only")
    if not s.title:
        probs.append("$.title: required")
    for i, p in enumerate(spec.get("participants", [])):
        if "id" not in p or "label" not in p:
            probs.append(f"$.participants[{i}]: id and label are required")
            continue
        s.participants.append(Participant(id=str(p["id"]), label=str(p["label"]), sub=str(p.get("sub", "")),
                                          icon=p.get("icon"), status=p.get("status", "verified"),
                                          details=dict(p.get("details", {}))))
    ids = {p.id for p in s.participants}
    if len(ids) != len(s.participants):
        probs.append("$.participants: duplicate id")

    def check(steps: list[dict], at: str) -> None:
        for i, st in enumerate(steps):
            here = f"{at}[{i}]"
            if "frame" in st:
                check(st.get("steps", []), here + ".steps")
                if st.get("else"):
                    check(st["else"].get("steps", []), here + ".else.steps")
            elif "note" in st:
                for o in st.get("over", []):
                    if o not in ids:
                        probs.append(f"{here}.over: unknown participant '{o}'")
            elif "divider" in st:
                pass
            else:
                for end in ("from", "to"):
                    if st.get(end) not in ids:
                        probs.append(f"{here}.{end}: unknown participant '{st.get(end)}'")
                if st.get("kind", "primary") not in T.EDGE_KINDS:
                    probs.append(f"{here}.kind: '{st.get('kind')}' not in {sorted(T.EDGE_KINDS)}")

    s.steps = list(spec.get("steps", []))
    check(s.steps, "$.steps")
    if probs:
        raise SpecError(probs)
    return s


class SequenceRenderer:
    def __init__(self, s: Sequence, lib: LogoLibrary, theme: str, embed_fonts: bool = True) -> None:
        self.s, self.theme, self.pal = s, theme, T.PALETTES[theme]
        self.sym = C.Symbols(lib)
        self.embed_fonts = embed_fonts
        self.counter = 0
        self.kinds: list[str] = []
        self.msgs: list[dict] = []
        widest = max([text_width(p.label, T.NODE_TITLE_FS, 600) + 70 for p in s.participants] + [s.col_width])
        self.pitch = widest + 40
        for i, p in enumerate(s.participants):
            p.x = T.MARGIN + widest / 2 + 10 + i * self.pitch
        self.box_w = widest
        self.top = (T.HEADER_H if s.header else T.MARGIN) + 8

    def _px(self, pid: str) -> float:
        return next(p.x for p in self.s.participants if p.id == pid)

    def _span(self, steps: list[dict]) -> tuple[float, float]:
        xs: list[float] = []
        for st in steps:
            if "frame" in st:
                xs += list(self._span(st.get("steps", []) + st.get("else", {}).get("steps", [])))
            elif "note" in st:
                xs += [self._px(o) for o in st.get("over", [])]
            elif "from" in st:
                xs += [self._px(st["from"]), self._px(st["to"])]
        if not xs:
            return (self.s.participants[0].x, self.s.participants[-1].x)
        return (min(xs), max(xs))

    def _steps(self, steps: list[dict], y: float, depth: int, out: list[str]) -> float:
        for st in steps:
            if "frame" in st:
                y = self._frame(st, y, depth, out)
            elif "note" in st:
                y = self._note(st, y, out)
            elif "divider" in st:
                y = self._divider(st, y, out)
            else:
                y = self._message(st, y, out)
        return y

    def _message(self, st: dict, y: float, out: list[str]) -> float:
        kind = st.get("kind", "primary")
        if kind not in self.kinds:
            self.kinds.append(kind)
        k = T.EDGE_KINDS[kind]
        self.counter += 1
        idx = len(self.msgs)
        label = st.get("label", "")
        if self.s.numbered:
            label = f"{self.counter}. {label}"
        x0, x1 = self._px(st["from"]), self._px(st["to"])
        dash = f' stroke-dasharray="{k["dash"]}"' if k["dash"] else ""
        col = k[self.theme]
        self.msgs.append({"i": idx, "from": st["from"], "to": st["to"], "label": st.get("label", ""), "kind": kind,
                          "details": st.get("details", {})})
        tw = text_width(label, T.EDGE_FS, T.EDGE_FW) + 14
        if x0 == x1:
            y += 18
            pts = [(x0, y), (x0 + 46, y), (x0 + 46, y + 22), (x0 + 2, y + 22)]
            path = C.rounded_path(pts, 6)
            lx, ly = x0 + 54, y + 3
            out.append(f'<path class="edge msg" data-i="{idx}" data-src="{esc(st["from"])}" data-dst="{esc(st["to"])}" '
                       f'data-kind="{kind}" d="{path}" fill="none" stroke="{col}" stroke-width="{k["width"]}" stroke-linecap="{k["cap"]}"{dash} '
                       f'marker-end="url(#arr-{kind})"/>')
            out.append(self._label(idx, kind, label, lx, ly - 9, tw, anchor="start"))
            return y + SELF_H - 18
        y += MSG_H
        out.append(f'<path class="edge msg" data-i="{idx}" data-src="{esc(st["from"])}" data-dst="{esc(st["to"])}" '
                   f'data-kind="{kind}" d="M{x0:.1f},{y:.1f} L{x1 + (-3 if x1 > x0 else 3):.1f},{y:.1f}" fill="none" '
                   f'stroke="{col}" stroke-width="{k["width"]}" stroke-linecap="{k["cap"]}"{dash} marker-end="url(#arr-{kind})"/>')
        out.append(self._label(idx, kind, label, (x0 + x1) / 2 - tw / 2, y - 23, tw))
        return y

    def _label(self, idx: int, kind: str, label: str, x: float, y: float, w: float, anchor: str = "middle") -> str:
        k = T.EDGE_KINDS[kind]
        col = k[self.theme] if kind not in ("secondary", "deploy", "return") else self.pal["muted"]
        return (f'<g class="elabel" data-i="{idx}" data-kind="{kind}" data-box="{x:.1f},{y:.1f},{w:.1f},18">'
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="18" rx="9" fill="{self.pal["label_bg"]}" '
                f'fill-opacity="0.96"/><text x="{x + w / 2:.1f}" y="{y + 13:.1f}" font-size="{T.EDGE_FS}" '
                f'font-weight="{T.EDGE_FW}" fill="{col}" text-anchor="middle">{esc(label)}</text></g>')

    def _note(self, st: dict, y: float, out: list[str]) -> float:
        over = st.get("over") or [self.s.participants[0].id]
        xs = [self._px(o) for o in over]
        x0, x1 = min(xs) - 70, max(xs) + 70
        lines = wrap(st["note"], x1 - x0 - 24, 11.5)
        h = 14 + 16 * len(lines)
        y += 14
        fill, stroke, dot = T.TONES[st.get("tone", "amber")][self.theme]
        out.append(f'<g class="panel" data-box="{x0:.1f},{y:.1f},{x1 - x0:.1f},{h:.1f}"><rect x="{x0:.1f}" y="{y:.1f}" '
                   f'width="{x1 - x0:.1f}" height="{h:.1f}" rx="10" fill="{fill}" stroke="{stroke}"/>'
                   f'<rect x="{x0 + 4:.1f}" y="{y + 8:.1f}" width="2.5" height="{max(6, h - 16):.1f}" rx="1.25" fill="{dot}"/>')
        for j, ln in enumerate(lines):
            out.append(f'<text x="{x0 + 12:.1f}" y="{y + 19 + j * 16:.1f}" font-size="11.5" fill="{self.pal["ink"]}">{esc(ln)}</text>')
        out.append("</g>")
        return y + h

    def _divider(self, st: dict, y: float, out: list[str]) -> float:
        y += DIV_H / 2 + 6
        x0, x1 = T.MARGIN, self.s.participants[-1].x + self.box_w / 2
        tw = text_width(st["divider"], 11, 600) + 20
        cx = (x0 + x1) / 2
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{self.pal["rule"]}" stroke-dasharray="4 4"/>'
                   f'<rect x="{cx - tw / 2:.1f}" y="{y - 10:.1f}" width="{tw:.1f}" height="20" rx="10" fill="{self.pal["paper"]}" '
                   f'stroke="{self.pal["rule"]}"/><text x="{cx:.1f}" y="{y + 4:.1f}" font-size="11" font-weight="600" '
                   f'fill="{self.pal["muted"]}" text-anchor="middle">{esc(st["divider"])}</text>')
        return y + DIV_H / 2 - 6

    def _frame(self, st: dict, y: float, depth: int, out: list[str]) -> float:
        lo, hi = self._span(st.get("steps", []) + st.get("else", {}).get("steps", []))
        pad = 90 - depth * 12
        x0, x1 = lo - pad, hi + pad
        y0 = y + 12
        inner: list[str] = []
        y = self._steps(st.get("steps", []), y0 + FRAME_TOP - 16, depth + 1, inner)
        if st.get("else"):
            y += 14
            inner.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{x1:.1f}" y2="{y:.1f}" stroke="{self.pal["muted"]}" '
                         f'stroke-dasharray="5 4"/><rect x="{x0 + 6:.1f}" y="{y + 3:.1f}" '
                         f'width="{text_width("[" + st["else"].get("label", "else") + "]", 10.5, mono=True) + 8:.1f}" height="15" '
                         f'rx="3" fill="{self.pal["paper"]}"/><text x="{x0 + 10:.1f}" y="{y + 14:.1f}" font-size="10.5" '
                         f'font-family="{T.FONT_MONO}" fill="{self.pal["muted"]}">[{esc(st["else"].get("label", "else"))}]</text>')
            y = self._steps(st["else"].get("steps", []), y + 6, depth + 1, inner)
        y1 = y + FRAME_BOTTOM + 8
        tag = f'{st["frame"]}'
        tw = text_width(tag, 10.5, 700, mono=True) + 16
        lw = text_width(f"[{st.get('label', '')}]", 10.5, mono=True) + 8
        out.append(f'<g class="frame"><rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="6" '
                   f'fill="none" stroke="{self.pal["muted"]}" stroke-opacity="0.7"/>'
                   f'<path d="M{x0:.1f},{y0 + 20:.1f} H{x0 + tw:.1f} L{x0 + tw + 8:.1f},{y0 + 12:.1f} V{y0:.1f}" '
                   f'fill="{self.pal["paper"]}" stroke="{self.pal["muted"]}" stroke-opacity="0.7"/>'
                   f'<text x="{x0 + 8:.1f}" y="{y0 + 14:.1f}" font-size="10.5" font-weight="700" font-family="{T.FONT_MONO}" '
                   f'fill="{self.pal["ink"]}">{esc(tag)}</text>'
                   f'<rect x="{x0 + tw + 12:.1f}" y="{y0 + 3:.1f}" width="{lw:.1f}" height="15" rx="3" fill="{self.pal["paper"]}"/>'
                   f'<text x="{x0 + tw + 16:.1f}" y="{y0 + 14:.1f}" font-size="10.5" '
                   f'font-family="{T.FONT_MONO}" fill="{self.pal["muted"]}">[{esc(st.get("label", ""))}]</text></g>')
        out += inner
        return y1

    def _head(self, p: Participant) -> str:
        x, y, w, h = p.x - self.box_w / 2, self.top, self.box_w, HEAD_H
        st = T.STATUSES.get(p.status, T.STATUSES["verified"])
        dash = f' stroke-dasharray="{st["dash"]}"' if st["dash"] else ""
        shadow = ' filter="url(#lift)"' if self.pal["shadow"] else ""
        out = [f'<g class="node" id="n-{esc(p.id)}" data-id="{esc(p.id)}" data-kind="participant" '
               f'data-box="{x:.1f},{y:.1f},{w:.1f},{h:.1f}"><title>{esc(p.label)}</title>'
               f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{T.NODE_RX}" fill="{T.color(st["fill"], self.theme)}" '
               f'stroke="{T.color(st["stroke"], self.theme)}" stroke-width="1"{dash}{shadow}/>']
        if st.get("bar"):
            out.append(f'<rect x="{x + 4:.1f}" y="{y + 10:.1f}" width="2.5" height="{h - 20:.1f}" rx="1.25" '
                       f'fill="{T.color(st["bar"], self.theme)}"/>')
        tx = x + 14
        if p.icon:
            out.append(f'<rect x="{x + 12:.1f}" y="{y + (h - T.TILE) / 2:.1f}" width="{T.TILE}" height="{T.TILE}" rx="8" '
                       f'fill="{self.pal["tile"]}"/>')
            out.append(self.sym.use(p.icon, x + 17, y + (h - T.TILE) / 2 + 5, T.TILE - 10))
            tx = x + 54
        ty = y + (25 if p.sub else 32)
        out.append(f'<text class="t" x="{tx:.1f}" y="{ty:.1f}" font-size="{T.NODE_TITLE_FS}" font-weight="600" fill="{self.pal["ink"]}">{esc(p.label)}</text>')
        if p.sub:
            out.append(f'<text class="t" x="{tx:.1f}" y="{ty + 15:.1f}" font-size="{T.NODE_SUB_FS}" fill="{self.pal["muted"]}">{esc(p.sub)}</text>')
        out.append("</g>")
        return "".join(out)

    def render(self) -> str:
        s = self.s
        self.counter, self.msgs, self.kinds = 0, [], []
        body: list[str] = []
        end = self._steps(s.steps, self.top + HEAD_H, 0, body) + 30
        width = max(s.participants[-1].x + self.box_w / 2 + T.MARGIN,
                    C.header_width(s.number, s.title, s.subtitle) if s.header else 0,
                    C.legend_width(s.legend, self.kinds, [], False))
        ch = end + 16
        total = ch + C.legend_height(s.legend, self.kinds, [], False, width, s.sources)
        lifelines = "".join(
            f'<line class="lifeline" x1="{p.x:.1f}" y1="{self.top + HEAD_H:.1f}" x2="{p.x:.1f}" y2="{end:.1f}" '
            f'stroke="{self.pal["node_stroke"]}" stroke-width="1" stroke-dasharray="3 4"/>' for p in s.participants)
        heads = "".join(self._head(p) for p in s.participants)
        title = f"Fig. {s.number} · {s.title}" if s.number else s.title
        parts = [C.open_svg(width, total, ch, title, self.theme, s.id), None,
                 C.background(s.background, width, total, ch, self.theme),
                 C.header(s.number, s.title, s.subtitle, self.theme) if s.header else "",
                 lifelines, heads, *body,
                 C.legend(s.legend, self.kinds, [], False, ch, width, self.theme, s.sources), "</svg>"]
        parts[1] = C.defs(self.theme, self.embed_fonts, self.sym)
        return "".join(parts)

    def data(self) -> dict:
        if not self.msgs:
            self.render()
        return {"nodes": [{"id": p.id, "label": p.label, "sub": p.sub, "kind": "participant", "status": p.status,
                           "icon": self.sym.lib.title(p.icon) if p.icon else "", "badge": "", "details": p.details}
                          for p in self.s.participants],
                "edges": self.msgs, "groups": [], "kinds": {k: v["name"] for k, v in T.EDGE_KINDS.items()}}
