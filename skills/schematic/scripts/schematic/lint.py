"""Layout lint: render the SVG in headless Chromium and measure real glyph boxes.

Rules (each issue is reported as "<rule>: <subject>"):
  overflow      text that leaves its node
  node-overlap  nodes, badges or notes closer than 6 px
  edge-x-node   an edge segment running through a node that is not one of its ends
  edge-x-label  an edge running through a group title or another edge's label
  label-x       an edge label on a node, group title or another label
  straddle      a node or group partly inside a group
  header        a node inside a group's title band
  edge-overlap  two unrelated edges sharing a collinear stretch
  canvas        anything outside the drawable area, or text wider than the image
"""
from __future__ import annotations

import html
import json
import re
import tempfile
from pathlib import Path

from .chrome import dump_dom

JS = r"""
document.fonts.ready.then(() => {
  const svg = document.querySelector('svg');
  const W = +svg.getAttribute('width'), CH = +svg.dataset.contentH;
  const box = el => el.dataset.box.split(',').map(Number);
  const R = (x, y, w, h) => ({x, y, w, h});
  const bb = el => { const b = el.getBBox(); return R(b.x, b.y, b.width, b.height); };
  const inter = (a, b, m = 0) => a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m;
  const contains = (o, i, m = 0) => i.x >= o.x - m && i.y >= o.y - m && i.x + i.w <= o.x + o.w + m && i.y + i.h <= o.y + o.h + m;
  const issues = [], add = (k, m) => issues.push(k + ': ' + m);
  const nodes = [...svg.querySelectorAll('g.node')].map(g => ({id: g.dataset.id, r: R(...box(g)), g}));
  const badges = [...svg.querySelectorAll('g.badge')].map(g => ({id: g.closest('g.node').dataset.id, r: R(...box(g))}));
  const groups = [...svg.querySelectorAll('g.group')].map(g => ({id: g.dataset.id, r: R(...box(g)), lr: bb(g.querySelector('text'))}));
  const panels = [...svg.querySelectorAll('g.panel')].map(g => ({r: R(...box(g)), t: g.textContent.slice(0, 30)}));
  const labels = [...svg.querySelectorAll('g.elabel')].map(g => ({i: g.dataset.i, r: R(...box(g)), t: g.textContent}));
  const edges = [...svg.querySelectorAll('path.edge[data-pts]')].map(p => ({i: p.dataset.i, s: p.dataset.src, d: p.dataset.dst,
      pts: p.dataset.pts.split(';').map(q => q.split(',').map(Number))}));
  for (const n of nodes) for (const t of n.g.querySelectorAll('text.t')) {
    if (!t.textContent.trim()) continue;
    const r = bb(t);
    if (!contains(n.r, r, -2)) add('overflow', `${n.id} "${t.textContent.slice(0, 40)}" by ${Math.max(1, Math.round(r.x + r.w - n.r.x - n.r.w + 2))}px`);
  }
  const solids = nodes.map(n => ({id: n.id, r: n.r})).concat(badges.map(b => ({id: b.id + '#badge', r: b.r, owner: b.id})));
  for (let a = 0; a < solids.length; a++) for (let b = a + 1; b < solids.length; b++) {
    const A = solids[a], B = solids[b];
    if (A.owner === B.id || B.owner === A.id || (A.owner && A.owner === B.owner)) continue;
    if (inter(A.r, B.r, 6)) add('node-overlap', `${A.id} ~ ${B.id}`);
  }
  for (const p of panels) for (const n of solids) if (inter(p.r, n.r, 4)) add('node-overlap', `note "${p.t}" ~ ${n.id}`);
  for (const g of groups) {
    for (const n of nodes) if (inter(g.r, n.r) && !contains(g.r, n.r)) add('straddle', `${n.id} / group ${g.id}`);
    for (const n of nodes) if (contains(g.r, n.r) && n.r.y < g.r.y + 34) add('header', `${n.id} in title band of group ${g.id}`);
    for (const h of groups) if (h !== g && h.id > g.id && inter(g.r, h.r) && !contains(g.r, h.r) && !contains(h.r, g.r)) add('straddle', `group ${h.id} / group ${g.id}`);
    for (const n of solids) if (inter(g.lr, n.r, 3)) add('label-x', `group title ${g.id} ~ ${n.id}`);
  }
  const segs = [];
  for (const e of edges) for (let k = 0; k < e.pts.length - 1; k++) {
    const [x1, y1] = e.pts[k], [x2, y2] = e.pts[k + 1];
    const r = R(Math.min(x1, x2) - 0.5, Math.min(y1, y2) - 0.5, Math.abs(x2 - x1) + 1, Math.abs(y2 - y1) + 1);
    segs.push({e, r, h: Math.abs(y1 - y2) < 0.5});
    for (const n of nodes) {
      const s = R(n.r.x + 1, n.r.y + 1, n.r.w - 2, n.r.h - 2);
      const end = n.id === e.s || n.id === e.d;
      const first = k === 0 && n.id === e.s, last = k === e.pts.length - 2 && n.id === e.d;
      if (!end && inter(r, s)) add('edge-x-node', `edge ${e.s}->${e.d} runs through ${n.id}`);
      else if (end && !first && !last && inter(r, s)) add('edge-x-node', `edge ${e.s}->${e.d} re-enters ${n.id}`);
    }
    for (const g of groups) if (inter(r, g.lr, 2)) add('edge-x-label', `edge ${e.s}->${e.d} crosses title of group ${g.id}`);
    for (const p of panels) if (inter(r, p.r)) add('edge-x-label', `edge ${e.s}->${e.d} crosses note "${p.t}"`);
    for (const l of labels) {
      if (l.i === e.i) continue;
      const o = edges.find(q => q.i === l.i);
      if (o && (o.s === e.s || o.d === e.d)) continue;
      if (inter(r, l.r, 1)) add('edge-x-label', `edge ${e.s}->${e.d} crosses label "${l.t}"`);
    }
  }
  for (let a = 0; a < segs.length; a++) for (let b = a + 1; b < segs.length; b++) {
    const A = segs[a], B = segs[b];
    if (A.e === B.e || A.h !== B.h) continue;
    if (A.e.s === B.e.s || A.e.d === B.e.d || A.e.s === B.e.d || A.e.d === B.e.s) continue;
    const ov = A.h ? (Math.abs(A.r.y - B.r.y) < 3 && Math.min(A.r.x + A.r.w, B.r.x + B.r.w) - Math.max(A.r.x, B.r.x) > 4)
                   : (Math.abs(A.r.x - B.r.x) < 3 && Math.min(A.r.y + A.r.h, B.r.y + B.r.h) - Math.max(A.r.y, B.r.y) > 4);
    if (ov) add('edge-overlap', `${A.e.s}->${A.e.d} ~ ${B.e.s}->${B.e.d}`);
  }
  for (const l of labels) {
    for (const n of solids) if (inter(l.r, n.r, 2)) add('label-x', `label "${l.t}" ~ ${n.id}`);
    for (const g of groups) if (inter(l.r, g.lr, 2)) add('label-x', `label "${l.t}" ~ title of group ${g.id}`);
    for (const m of labels) if (m !== l && +m.i > +l.i && inter(l.r, m.r, 2)) add('label-x', `label "${l.t}" ~ label "${m.t}"`);
  }
  const top = svg.querySelector('text.hdr') ? 78 : 8;
  const all = nodes.map(n => [n.id, n.r]).concat(groups.map(g => ['group ' + g.id, g.r]), labels.map(l => ['label ' + l.t, l.r]));
  for (const [k, r] of all) if (r.x < 6 || r.y < top || r.x + r.w > W - 6 || r.y + r.h > CH - 4) add('canvas', k);
  for (const t of svg.querySelectorAll('g.legend text, text.src, text.hdr')) { const r = bb(t); if (r.x + r.w > W - 12) add('canvas', 'text wider than image: ' + t.textContent.slice(0, 40)); }
  document.body.setAttribute('data-result', JSON.stringify([...new Set(issues)]));
});
"""


def lint_svg(svg_text: str) -> list[str]:
    page = f"<!doctype html><html><body style='margin:0'>{svg_text}<script>{JS}</script></body></html>"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "lint.html"
        p.write_text(page, encoding="utf-8")
        out = dump_dom(p)
    m = re.search(r'data-result="([^"]*)"', out)
    if not m:
        return ["lint: no result (the browser did not render the page)"]
    return json.loads(html.unescape(m.group(1)))
