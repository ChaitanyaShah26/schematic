"""Deterministic text measurement and wrapping.

The bundled Geist / Geist Mono fonts are embedded in every SVG, so these
width estimates match what a browser draws closely enough for layout. The
headless-browser lint (lint.py) measures real glyph boxes and catches the rest.
"""
from __future__ import annotations

import html

_NARROW = set("iIl|!.,:;'`")
_SEMI = set("fjrt()[]{}/\\\"-")
_WIDE = set("mwMW@%")


def char_em(ch: str) -> float:
    if ch == " ":
        return 0.27
    if ch in _NARROW:
        return 0.27
    if ch in _SEMI:
        return 0.36
    if ch in _WIDE:
        return 0.86
    if ch.isdigit():
        return 0.6
    if ch.isupper():
        return 0.68
    if ch.islower():
        return 0.56
    if ord(ch) > 0x2E80:  # CJK and other full-width scripts
        return 1.0
    return 0.58


def text_width(text: str, size: float, weight: int = 400, mono: bool = False) -> float:
    if mono:
        return len(text) * size * 0.6
    w = sum(char_em(c) for c in text) * size
    return w * (1.0 + max(0, weight - 400) / 2500)


def wrap(text: str, max_width: float, size: float, weight: int = 400, mono: bool = False) -> list[str]:
    """Greedy word wrap that honours explicit newlines. Never splits a word."""
    lines: list[str] = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for word in words:
            cand = f"{cur} {word}".strip()
            if cur and text_width(cand, size, weight, mono) > max_width:
                lines.append(cur)
                cur = word
            else:
                cur = cand
        lines.append(cur)
    return lines


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)
