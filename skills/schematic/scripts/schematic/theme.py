"""Design tokens. Every colour, stroke and font size used by the renderers.

Changing a value here changes every diagram, which is the point: one house
style, applied identically on every machine.

The look is "quiet ink on paper": warm off-white paper, hairline cards with a
soft lift, zones drawn as captioned outlines (like a fieldset), thin rounded
connectors with open chevrons, and colour reserved for meaning.
"""
from __future__ import annotations

FONT_SANS = "SXSans, Geist, ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "SXMono, 'Geist Mono', ui-monospace, Menlo, Consolas, monospace"

# Typography (px)
TITLE_FS, SUBTITLE_FS, KICKER_FS = 21, 13, 10.5
NODE_TITLE_FS, NODE_SUB_FS, NODE_ID_FS = 13, 10.5, 9
NODE_TITLE_LH, NODE_SUB_LH, NODE_ID_LH = 16, 13.5, 12
GROUP_FS, EDGE_FS, LEGEND_FS, SOURCE_FS = 11.5, 10.5, 10.5, 10
EDGE_FW = 500  # edge label weight
TILE = 32  # logo tile edge
HEADER_H = 104  # kicker + title + subtitle band height
MARGIN = 36
NODE_RX, GROUP_RX = 12, 16

PALETTES = {
    "light": {
        "paper": "#fbfaf7", "dots": "#e4e1d8", "ink": "#1c1b19", "muted": "#6f6b63", "faint": "#9b968c",
        "node": "#ffffff", "node_stroke": "#dcd8ce", "tile": "#f3f1ec", "tile_stroke": "#f3f1ec",
        "label_bg": "#fbfaf7", "rule": "#e4e1d8", "accent": "#0b7a75", "shadow": 0.07,
    },
    "dark": {
        "paper": "#121316", "dots": "#24262b", "ink": "#ecebe7", "muted": "#a19d94", "faint": "#77736b",
        "node": "#1b1c20", "node_stroke": "#33353b", "tile": "#f3f1ec", "tile_stroke": "#f3f1ec",
        "label_bg": "#121316", "rule": "#2c2e33", "accent": "#3cc7be", "shadow": 0.0,
    },
}

# Edge kinds: semantic meaning is fixed; only the legend wording may be overridden per diagram.
# "cap" is the stroke-linecap: round caps turn the event dash pattern into dots.
EDGE_KINDS = {
    "primary":   {"light": "#0b7a75", "dark": "#3cc7be", "dash": "",      "width": 2.0, "cap": "round", "name": "primary request / data flow"},
    "secondary": {"light": "#6f6b63", "dark": "#a19d94", "dash": "",      "width": 1.2, "cap": "round", "name": "internal call / data access"},
    "async":     {"light": "#5b5bd6", "dark": "#9d9cf5", "dash": "6 4",   "width": 1.5, "cap": "butt",  "name": "async / queue / background"},
    "event":     {"light": "#b26b00", "dark": "#e9a23b", "dash": "0.1 5", "width": 2.2, "cap": "round", "name": "event / message published"},
    "deploy":    {"light": "#a39e94", "dark": "#6c6860", "dash": "2 3",   "width": 1.2, "cap": "butt",  "name": "build / deploy / replication"},
    "problem":   {"light": "#c92a2a", "dark": "#ff6b6b", "dash": "",      "width": 2.2, "cap": "round", "name": "problem path (finding)"},
    "proposed":  {"light": "#2f9e44", "dark": "#69db7c", "dash": "10 4",  "width": 1.8, "cap": "butt",  "name": "proposed flow (target state)"},
    "return":    {"light": "#8a857b", "dark": "#8d897f", "dash": "4 3",   "width": 1.1, "cap": "butt",  "name": "response / return"},
}

# Node status: how sure we are, or which state of the system the node belongs to.
# "bar" is the accent strip drawn inside the card's left edge (None = no strip).
STATUSES = {
    "verified":   {"stroke": "node_stroke", "dash": "",    "fill": "node", "bar": None,      "name": "verified (code / runtime)"},
    "inferred":   {"stroke": {"light": "#a39e94", "dark": "#6c6860"}, "dash": "4 3", "fill": "node", "bar": None,
                   "name": "inferred / not observable"},
    "proposed":   {"stroke": {"light": "#b8dfc0", "dark": "#2b4a33"}, "dash": "", "fill": "node",
                   "bar": {"light": "#2f9e44", "dark": "#69db7c"}, "name": "proposed (target state)"},
    "deprecated": {"stroke": "node_stroke", "dash": "2 3", "fill": {"light": "#f6f4ef", "dark": "#17181b"},
                   "bar": {"light": "#a39e94", "dark": "#6c6860"}, "name": "deprecated / removed"},
    "external":   {"stroke": {"light": "#d4d3f3", "dark": "#34345a"}, "dash": "", "fill": "node",
                   "bar": {"light": "#5b5bd6", "dark": "#9d9cf5"}, "name": "external / third party"},
}

# Group tones: (faint zone fill, outline, caption dot) per theme. Zones are captioned outlines,
# so the fill stays barely visible and the tone mostly shows in the outline and caption dot.
TONES = {
    "slate":  {"light": ("#f6f5f1", "#dcd8ce", "#8a857b"), "dark": ("#16171a", "#2f3136", "#8d897f")},
    "blue":   {"light": ("#f3f7fb", "#c9d9ea", "#3d7cc9"), "dark": ("#141a22", "#253447", "#6ea8ec")},
    "indigo": {"light": ("#f5f5fc", "#d4d3f3", "#5b5bd6"), "dark": ("#17172a", "#2f2f55", "#9d9cf5")},
    "violet": {"light": ("#f8f4fb", "#e0d0ec", "#8e4ec6"), "dark": ("#1b1522", "#3a2a4b", "#c294eb")},
    "green":  {"light": ("#f3f8f3", "#c7e2cc", "#2f9e44"), "dark": ("#141b16", "#25402b", "#69db7c")},
    "teal":   {"light": ("#f1f8f7", "#bfe0dd", "#0b7a75"), "dark": ("#121b1b", "#1f4240", "#3cc7be")},
    "amber":  {"light": ("#fcf7ee", "#ecd7ad", "#b26b00"), "dark": ("#1f1a11", "#4a3a1c", "#e9a23b")},
    "rose":   {"light": ("#fcf3f3", "#efc9c9", "#c92a2a"), "dark": ("#211416", "#4a2529", "#ff8787")},
}

SEVERITY = {
    "critical": "#c92a2a", "high": "#d9480f", "medium": "#b26b00", "low": "#6f6b63",
    "info": "#3d7cc9", "target": "#2f9e44",
}


def color(token: str | dict, theme: str) -> str:
    """Resolve a palette token name, literal hex, or per-theme dict to a hex colour."""
    if isinstance(token, dict):
        return token[theme]
    return PALETTES[theme].get(token, token)


def edge_color(kind: str, theme: str) -> str:
    return EDGE_KINDS[kind][theme]
