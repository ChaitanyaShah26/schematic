"""Grid layout and orthogonal edge routing for graph diagrams.

Nodes sit on a column/row grid. Gaps between rows and columns grow
automatically to make room for group frames (padding + title band), so nested
zones never collide with neighbours. Edges leave and enter node sides; several
edges on one side are spread evenly, and edges that would share a channel are
offset so they stay distinguishable.
"""
from __future__ import annotations

import math
from collections import defaultdict

from . import theme as T
from .model import Diagram, Edge, Group, Node
from .text import text_width, wrap

GROUP_BAND = 30  # group title band height


def _cfg(d: Diagram) -> dict:
    lay = {"col_width": 220, "row_height": 60, "col_gap": 96, "row_gap": 48, "uniform_rows": True}
    lay.update(d.layout or {})
    return lay


def _text_left(n: Node) -> float:
    return n.x + (12 + T.TILE + 10 if n.icon else 14)


def _natural_size(n: Node) -> None:
    if n.kind == "table":
        n.title_lines = [n.label]
        n.h = n.h or 38 + 17 * max(1, len(n.fields)) + 8
        return
    if n.kind == "note":
        n.title_lines = wrap(n.label, n.w - 32, 13, 700)
        body: list[str] = []
        for ln in n.lines:
            if len(ln) > 4 and ln.startswith("**") and ln.endswith("**"):
                body += [f"**{part}**" for part in wrap(ln[2:-2], n.w - 32, 11.5, 600)]
            else:
                body += wrap(ln, n.w - 32, 11.5)
        n.sub_lines = body
        n.h = n.h or 22 + 16 * len(n.title_lines) + 17 * len(body) + 12
        return
    avail = n.w - (12 + T.TILE + 10 if n.icon else 14) - 12
    n.title_lines = wrap(n.label, avail, T.NODE_TITLE_FS, 600)
    n.sub_lines = wrap(n.sub, avail, T.NODE_SUB_FS) if n.sub else []
    block = len(n.title_lines) * T.NODE_TITLE_LH + len(n.sub_lines) * T.NODE_SUB_LH + (T.NODE_ID_LH if n.show_id else 0)
    n.h = n.h or max(T.TILE + 22, block + 22)


def _group_tree(d: Diagram) -> dict[str, list[str]]:
    """Map group id -> leaf node ids (recursively)."""
    by_id = {g.id: g for g in d.groups}
    memo: dict[str, list[str]] = {}

    def leaves(gid: str, stack: tuple[str, ...] = ()) -> list[str]:
        if gid in stack:
            raise ValueError(f"group cycle: {' -> '.join(stack + (gid,))}")
        if gid not in memo:
            out: list[str] = []
            for m in by_id[gid].members:
                out += leaves(m, stack + (gid,)) if m in by_id else [m]
            memo[gid] = out
        return memo[gid]

    return {g.id: leaves(g.id) for g in d.groups}


def _stacks(d: Diagram, leaves: dict[str, list[str]]) -> tuple[dict, dict, dict, dict]:
    """Extra space needed above/below each row band and left/right of each column band."""
    by_id = {g.id: g for g in d.groups}
    nodes = {n.id: n for n in d.nodes if n.x is None}
    span: dict[str, tuple[int, int, int, int]] = {}
    for gid, ids in leaves.items():
        grid = [nodes[i] for i in ids if i in nodes]
        if not grid:
            continue
        span[gid] = (min(int(n.row) for n in grid), max(int(n.row) + n.rows - 1 for n in grid),
                     min(int(n.col) for n in grid), max(int(n.col) + n.span - 1 for n in grid))
    memo: dict[tuple[str, int], float] = {}

    def stack(gid: str, edge: int) -> float:  # edge: 0 top, 1 bottom, 2 left, 3 right
        key = (gid, edge)
        if key not in memo:
            g = by_id[gid]
            own = g.pad + (GROUP_BAND if edge == 0 else 0)
            inner = [stack(c, edge) for c in g.members if c in by_id and c in span and span[c][edge] == span[gid][edge]]
            memo[key] = own + max(inner, default=0)
        return memo[key]

    above, below, left, right = defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
    for gid, (r0, r1, c0, c1) in span.items():
        above[r0] = max(above[r0], stack(gid, 0))
        below[r1] = max(below[r1], stack(gid, 1))
        left[c0] = max(left[c0], stack(gid, 2))
        right[c1] = max(right[c1], stack(gid, 3))
    return above, below, left, right


def _bands(count: int, size: list[float], base_gap: float, pre: dict, post: dict, start: float,
           overrides: dict) -> list[float]:
    pos, cur = [], start + pre.get(0, 0)
    for i in range(count):
        pos.append(cur)
        gap = float(overrides.get(str(i + 1), base_gap))
        cur += size[i] + post.get(i, 0) + gap + pre.get(i + 1, 0)
    return pos


def _frac(pos: list[float], size: list[float], v: float, gap_after: float) -> float:
    i = int(math.floor(v))
    return pos[i] + (v - i) * (size[i] + gap_after)


def layout_nodes(d: Diagram) -> None:
    cfg = _cfg(d)
    cw, base_rh = float(cfg["col_width"]), float(cfg["row_height"])
    leaves = _group_tree(d)
    above, below, left, right = _stacks(d, leaves)
    grid = [n for n in d.nodes if n.x is None]
    ncols = max([int(n.col) + n.span for n in grid], default=1)
    nrows = max([int(n.row) + n.rows for n in grid], default=1)
    top = (T.HEADER_H if d.header else T.MARGIN) + 8
    colx = _bands(ncols, [cw] * ncols, float(cfg["col_gap"]), left, right, T.MARGIN, cfg.get("col_gaps", {}))
    for n in grid:
        c = int(n.col)
        n.x = _frac(colx, [cw] * ncols, n.col, float(cfg["col_gap"]))
        n.w = n.w or (colx[c + n.span - 1] + cw - colx[c])
    for n in d.nodes:
        if n.w is None:
            n.w = cw
        _natural_size(n)
    heights = [base_rh] * nrows
    for n in grid:
        if n.rows == 1:
            heights[int(n.row)] = max(heights[int(n.row)], n.h)
    rowy = _bands(nrows, heights, float(cfg["row_gap"]), above, below, top, cfg.get("row_gaps", {}))
    for n in grid:
        r = int(n.row)
        n.y = _frac(rowy, heights, n.row, float(cfg["row_gap"]))
        last = r + n.rows - 1
        if n.rows > 1:
            n.h = max(n.h, rowy[last] + heights[last] - rowy[r])
        elif cfg["uniform_rows"] and n.kind == "box" and n.row == r:
            n.h = max(n.h, heights[r])
    for n in d.nodes:
        if n.y is None:
            raise ValueError(f"node {n.id}: give either col/row or both x and y")
    _layout_groups(d, leaves)


def _layout_groups(d: Diagram, leaves: dict[str, list[str]]) -> None:
    by_id = {g.id: g for g in d.groups}
    done: set[str] = set()

    def place(g: Group) -> None:
        if g.id in done:
            return
        boxes = []
        for m in g.members:
            if m in by_id:
                place(by_id[m])
                c = by_id[m]
                boxes.append((c.x, c.y, c.x + c.w, c.y + c.h))
            else:
                n = d.node(m)
                boxes.append((n.x, n.y, n.x + n.w, n.y + n.h))
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        g.x, g.y = x0 - g.pad, y0 - g.pad - GROUP_BAND
        g.w, g.h = (x1 - x0) + 2 * g.pad, (y1 - y0) + 2 * g.pad + GROUP_BAND
        done.add(g.id)

    for g in d.groups:
        place(g)


# ----------------------------------------------------------------------------- edges
def _default_sides(a: Node, b: Node) -> tuple[str, str]:
    if b.x >= a.x + a.w:
        return "r", "l"
    if b.x + b.w <= a.x:
        return "l", "r"
    return ("b", "t") if b.cy > a.cy else ("t", "b")


def _spread(n: int) -> list[float]:
    if n == 1:
        return [0.0]
    width = min(0.64, 0.2 * (n - 1))
    return [-width / 2 + width * i / (n - 1) for i in range(n)]


def _assign_ports(d: Diagram) -> dict[tuple[int, str], tuple[str, float]]:
    ports: dict[tuple[int, str], tuple[str, float]] = {}
    slots: dict[tuple[str, str], list[tuple[float, int, str]]] = defaultdict(list)
    for e in d.edges:
        a, b = d.node(e.src), d.node(e.dst)
        ds, dt = _default_sides(a, b)
        s, t = e.from_side or ds, e.to_side or dt
        for end, node, side, other, off in (("s", a, s, b, e.from_offset), ("t", b, t, a, e.to_offset)):
            if off is not None:
                ports[(e.index, end)] = (side, float(off))
            else:
                key = other.cy if side in ("l", "r") else other.cx
                slots[(node.id, side)].append((key, e.index, end))
            ports.setdefault((e.index, end), (side, 0.0))
    for (_, side), items in slots.items():
        items.sort()
        for off, (_, idx, end) in zip(_spread(len(items)), items):
            ports[(idx, end)] = (side, off)
    return ports


def _elbows(p0, raw, s, t, e: Edge) -> list[tuple[float, float]]:
    if not e.via and s == t:  # same side on both ends: a U-shaped detour outside the nodes
        (x0, y0), (x1, y1) = p0, raw[-1]
        if s in ("l", "r"):
            mx = e.channel if e.channel is not None else (max(x0, x1) + 28 if s == "r" else min(x0, x1) - 28)
            return _clean([p0, (mx, y0), (mx, y1), (x1, y1)])
        my = e.channel if e.channel is not None else (max(y0, y1) + 28 if s == "b" else min(y0, y1) - 28)
        return _clean([p0, (x0, my), (x1, my), (x1, y1)])
    pts = [p0]
    go_h = s in ("l", "r")
    for i, (x1, y1) in enumerate(raw):
        x0, y0 = pts[-1]
        last = i == len(raw) - 1
        if abs(x0 - x1) > 0.5 and abs(y0 - y1) > 0.5:
            if not e.via and go_h and t in ("l", "r"):
                mx = e.channel if e.channel is not None else (x0 + x1) / 2
                if s == t:
                    mx = e.channel if e.channel is not None else (max(x0, x1) + 28 if s == "r" else min(x0, x1) - 28)
                pts += [(mx, y0), (mx, y1)]
            elif not e.via and not go_h and t in ("t", "b"):
                my = e.channel if e.channel is not None else (y0 + y1) / 2
                if s == t:
                    my = e.channel if e.channel is not None else (max(y0, y1) + 28 if s == "b" else min(y0, y1) - 28)
                pts += [(x0, my), (x1, my)]
            elif last:
                pts.append((x1, y0) if t in ("t", "b") else (x0, y1))
            else:
                pts.append((x1, y0) if go_h else (x0, y1))
        pts.append((x1, y1))
        go_h = abs(pts[-1][1] - pts[-2][1]) > 0.5
    return _clean(pts)


def _clean(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) < 0.5 and abs(p[1] - out[-1][1]) < 0.5:
            continue
        if len(out) >= 2:
            (ax, ay), (bx, by) = out[-2], out[-1]
            if (abs(ax - bx) < 0.5 and abs(bx - p[0]) < 0.5) or (abs(ay - by) < 0.5 and abs(by - p[1]) < 0.5):
                out[-1] = p
                continue
        out.append(p)
    return out


def _spread_channels(d: Diagram) -> None:
    """Offset parallel middle segments of different edges that would coincide."""
    buckets: dict[tuple[str, int], list[Edge]] = defaultdict(list)
    for e in d.edges:
        if e.via or e.channel is not None or len(e.points) != 4:
            continue
        (x0, y0), (x1, y1), (x2, y2), _ = e.points
        if abs(x1 - x2) < 0.5:  # vertical middle segment
            buckets[("v", round(x1 / 6))].append(e)
        elif abs(y1 - y2) < 0.5:
            buckets[("h", round(y1 / 6))].append(e)
    for (orient, _), edges in buckets.items():
        if len(edges) < 2:
            continue
        def extent(e: Edge) -> tuple[float, float]:
            a, b = e.points[1], e.points[2]
            return (min(a[1], b[1]), max(a[1], b[1])) if orient == "v" else (min(a[0], b[0]), max(a[0], b[0]))
        clash = any(extent(p)[0] < extent(q)[1] and extent(q)[0] < extent(p)[1]
                    for i, p in enumerate(edges) for q in edges[i + 1:]
                    if {p.src, p.dst}.isdisjoint({q.src, q.dst}) or (p.src != q.src and p.dst != q.dst))
        if not clash:
            continue
        edges.sort(key=lambda e: (extent(e)[0], e.index))
        n = len(edges)
        for k, e in enumerate(edges):
            delta = (k - (n - 1) / 2) * 12
            (x0, y0), (x1, y1), (x2, y2), (x3, y3) = e.points
            if orient == "v":
                e.points = [(x0, y0), (x1 + delta, y1), (x2 + delta, y2), (x3, y3)]
            else:
                e.points = [(x0, y0), (x1, y1 + delta), (x2, y2 + delta), (x3, y3)]


def route_edges(d: Diagram) -> None:
    ports = _assign_ports(d)
    for e in d.edges:
        a, b = d.node(e.src), d.node(e.dst)
        s, so = ports[(e.index, "s")]
        t, to = ports[(e.index, "t")]
        p0, p1 = a.side_point(s, so), b.side_point(t, to)
        e.points = _elbows(p0, [*e.via, p1], s, t, e)
    _spread_channels(d)


def label_center(e: Edge) -> tuple[float, float]:
    if e.label_pos:
        return e.label_pos
    segs = list(zip(e.points, e.points[1:]))
    if e.label_seg is not None:
        a, b = segs[max(0, min(e.label_seg, len(segs) - 1))]
    else:
        a, b = max(segs, key=lambda sg: abs(sg[1][0] - sg[0][0]) + abs(sg[1][1] - sg[0][1]))
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def label_box(e: Edge) -> tuple[float, float, float, float]:
    cx, cy = label_center(e)
    lines = e.label.split("\n")
    w = max(text_width(ln, T.EDGE_FS, T.EDGE_FW) for ln in lines) + 14
    h = 14 * len(lines) + 4
    return (cx - w / 2, cy - h / 2, w, h)


def content_bounds(d: Diagram) -> tuple[float, float]:
    xs = [n.x + n.w for n in d.nodes] + [g.x + g.w for g in d.groups]
    ys = [n.y + n.h for n in d.nodes] + [g.y + g.h for g in d.groups]
    for e in d.edges:
        xs += [p[0] for p in e.points]
        ys += [p[1] for p in e.points]
        if e.label:
            x, y, w, h = label_box(e)
            xs.append(x + w)
            ys.append(y + h)
    return max(xs, default=400) + T.MARGIN, max(ys, default=200) + 28


def layout(d: Diagram) -> None:
    layout_nodes(d)
    route_edges(d)
