"""Diagram spec model: parse a JSON/YAML spec into typed objects and validate it.

Validation collects every problem in one pass and reports each with a JSON
path, so the agent can fix the spec in one edit instead of trial and error.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .theme import EDGE_KINDS, SEVERITY, STATUSES, TONES

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")
SIDES = {"l", "r", "t", "b"}
NODE_KINDS = {"box", "table", "note"}
BACKGROUNDS = {"paper", "dots", "transparent"}


class SpecError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Node:
    id: str
    label: str
    sub: str = ""
    icon: str | None = None
    kind: str = "box"
    col: float = 0
    row: float = 0
    span: int = 1
    rows: int = 1
    x: float | None = None
    y: float | None = None
    w: float | None = None
    h: float | None = None
    status: str = "verified"
    badge: str = ""
    badge_tone: str = "critical"
    tag: str = ""
    show_id: bool = True
    fields: list[dict] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    tone: str = "amber"
    details: dict = field(default_factory=dict)
    # computed by layout
    title_lines: list[str] = field(default_factory=list)
    sub_lines: list[str] = field(default_factory=list)

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    def side_point(self, side: str, off: float) -> tuple[float, float]:
        """Point on ``side``; ``off`` is a fraction of the side (-0.5..0.5) or pixels (|off| > 1)."""
        if side in ("l", "r"):
            d = off * self.h if abs(off) <= 1 else off
            return (self.x if side == "l" else self.x + self.w, self.cy + d)
        d = off * self.w if abs(off) <= 1 else off
        return (self.cx + d, self.y if side == "t" else self.y + self.h)


@dataclass
class Group:
    id: str
    label: str
    members: list[str]
    icon: str | None = None
    tone: str = "slate"
    status: str = "verified"
    pad: float = 16
    x: float = 0
    y: float = 0
    w: float = 0
    h: float = 0


@dataclass
class Edge:
    src: str
    dst: str
    label: str = ""
    kind: str = "secondary"
    from_side: str | None = None
    to_side: str | None = None
    from_offset: float | None = None
    to_offset: float | None = None
    via: list[tuple[float, float]] = field(default_factory=list)
    channel: float | None = None
    label_pos: tuple[float, float] | None = None
    label_seg: int | None = None
    arrow: str = "end"
    details: dict = field(default_factory=dict)
    index: int = 0
    points: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class Diagram:
    id: str
    title: str
    type: str = "graph"
    number: str = ""
    subtitle: str = ""
    header: bool = True
    background: str = "paper"
    width: float | None = None
    layout: dict = field(default_factory=dict)
    nodes: list[Node] = field(default_factory=list)
    groups: list[Group] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    legend: dict = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    logo_dirs: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)
    base_dir: Path = field(default_factory=Path.cwd)

    def node(self, nid: str) -> Node:
        for n in self.nodes:
            if n.id == nid:
                return n
        raise KeyError(nid)


def load_spec(path: str | Path) -> dict:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix in (".yaml", ".yml"):
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise SystemExit("YAML specs need PyYAML (pip install pyyaml), or use JSON") from exc
        return yaml.safe_load(text)
    return json.loads(text)


def _pt(v: Any) -> tuple[float, float]:
    return (float(v[0]), float(v[1]))


def parse_graph(spec: dict, base_dir: Path) -> Diagram:
    probs: list[str] = []
    for key in ("id", "title"):
        if not spec.get(key):
            probs.append(f"$.{key}: required")
    d = Diagram(
        id=str(spec.get("id", "diagram")), title=str(spec.get("title", "")), type=spec.get("type", "graph"),
        number=str(spec.get("number", "")), subtitle=spec.get("subtitle", ""), header=spec.get("header", True),
        background=spec.get("background", "paper"), width=spec.get("width"), layout=spec.get("layout", {}),
        legend=spec.get("legend", {}), sources=list(spec.get("sources", [])), logo_dirs=list(spec.get("logo_dirs", [])),
        raw=spec, base_dir=base_dir,
    )
    if d.id and not ID_RE.match(d.id):
        probs.append(f"$.id: '{d.id}' must match {ID_RE.pattern} (used as the output file name)")
    if d.background not in BACKGROUNDS:
        probs.append(f"$.background: '{d.background}' not in {sorted(BACKGROUNDS)}")
    seen: set[str] = set()
    for i, n in enumerate(spec.get("nodes", [])):
        at = f"$.nodes[{i}]"
        try:
            node = Node(
                id=str(n["id"]), label=str(n.get("label", n.get("title", ""))), sub=str(n.get("sub", "")),
                icon=n.get("icon"), kind=n.get("kind", "box"), col=float(n.get("col", 0)), row=float(n.get("row", 0)),
                span=int(n.get("span", 1)), rows=int(n.get("rows", 1)), x=n.get("x"), y=n.get("y"), w=n.get("w"),
                h=n.get("h"), status=n.get("status", "verified"), badge=str(n.get("badge", "")),
                badge_tone=n.get("badge_tone", "critical"), tag=str(n.get("tag", "")), show_id=n.get("show_id", n.get("kind") != "note"),
                fields=list(n.get("fields", [])), lines=list(n.get("lines", [])), tone=n.get("tone", "amber"),
                details=dict(n.get("details", {})),
            )
        except (KeyError, TypeError, ValueError) as exc:
            probs.append(f"{at}: {exc!r}")
            continue
        if not ID_RE.match(node.id):
            probs.append(f"{at}.id: '{node.id}' must match {ID_RE.pattern}")
        if node.id in seen:
            probs.append(f"{at}.id: duplicate id '{node.id}'")
        seen.add(node.id)
        if node.kind not in NODE_KINDS:
            probs.append(f"{at}.kind: '{node.kind}' not in {sorted(NODE_KINDS)}")
        if node.status not in STATUSES:
            probs.append(f"{at}.status: '{node.status}' not in {sorted(STATUSES)}")
        if node.badge and node.badge_tone not in SEVERITY:
            probs.append(f"{at}.badge_tone: '{node.badge_tone}' not in {sorted(SEVERITY)}")
        if node.kind == "note" and node.tone not in TONES:
            probs.append(f"{at}.tone: '{node.tone}' not in {sorted(TONES)}")
        if not node.label:
            probs.append(f"{at}.label: required")
        d.nodes.append(node)
    for i, g in enumerate(spec.get("groups", [])):
        at = f"$.groups[{i}]"
        grp = Group(id=str(g.get("id", f"group-{i}")), label=str(g.get("label", "")), members=list(g.get("members", [])),
                    icon=g.get("icon"), tone=g.get("tone", "slate"), status=g.get("status", "verified"), pad=float(g.get("pad", 16)))
        if grp.tone not in TONES:
            probs.append(f"{at}.tone: '{grp.tone}' not in {sorted(TONES)}")
        if not grp.members:
            probs.append(f"{at}.members: a group needs at least one member")
        if grp.id in seen:
            probs.append(f"{at}.id: duplicate id '{grp.id}'")
        seen.add(grp.id)
        d.groups.append(grp)
    group_ids = {g.id for g in d.groups}
    node_ids = {n.id for n in d.nodes}
    for i, g in enumerate(d.groups):
        for m in g.members:
            if m not in node_ids and m not in group_ids:
                probs.append(f"$.groups[{i}].members: unknown member '{m}'")
    for i, e in enumerate(spec.get("edges", [])):
        at = f"$.edges[{i}]"
        src, dst = e.get("from"), e.get("to")
        edge = Edge(
            src=str(src), dst=str(dst), label=str(e.get("label", "")), kind=e.get("kind", "secondary"),
            from_side=e.get("from_side"), to_side=e.get("to_side"), from_offset=e.get("from_offset"),
            to_offset=e.get("to_offset"), via=[_pt(p) for p in e.get("via", [])], channel=e.get("channel"),
            label_pos=_pt(e["label_pos"]) if e.get("label_pos") else None, label_seg=e.get("label_seg"),
            arrow=e.get("arrow", "end"), details=dict(e.get("details", {})), index=i,
        )
        for end, val in (("from", src), ("to", dst)):
            if val not in node_ids:
                probs.append(f"{at}.{end}: unknown node '{val}'")
        if edge.kind not in EDGE_KINDS:
            probs.append(f"{at}.kind: '{edge.kind}' not in {sorted(EDGE_KINDS)}")
        for s in (edge.from_side, edge.to_side):
            if s is not None and s not in SIDES:
                probs.append(f"{at}: side '{s}' not in {sorted(SIDES)}")
        if edge.arrow not in ("end", "both", "none"):
            probs.append(f"{at}.arrow: must be end | both | none")
        if src == dst:
            probs.append(f"{at}: self-loops are not drawn in graph diagrams; use a sequence diagram")
        d.edges.append(edge)
    if probs:
        raise SpecError(probs)
    return d
