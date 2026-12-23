#!/usr/bin/env python3
"""Validate skills/*/SKILL.md against the Agent Skills specification (agentskills.io).

Checks: frontmatter fields and limits, name format and directory match, body length,
and that every relative link or script path mentioned in SKILL.md exists.
No dependencies; the frontmatter subset used by skills is parsed directly.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a YAML frontmatter block (---)")
    end = text.index("\n---", 4)
    block, body = text[4:end], text[end + 4:].lstrip("\n")
    data: dict = {}
    current = None
    for raw in block.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith((" ", "\t")):
            if current is None or not isinstance(data.get(current), dict):
                raise ValueError(f"unexpected indented line: {raw!r}")
            k, _, v = raw.strip().partition(":")
            data[current][k.strip()] = v.strip().strip('"').strip("'")
            continue
        k, _, v = raw.partition(":")
        k, v = k.strip(), v.strip()
        if v == "":
            data[k] = {}
            current = k
        else:
            data[k] = v.strip('"').strip("'")
            current = None
    return data, body


def check(skill_dir: Path) -> list[str]:
    errs: list[str] = []
    md = skill_dir / "SKILL.md"
    if not md.exists():
        return [f"{skill_dir}: SKILL.md missing"]
    text = md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(text)
    except ValueError as exc:
        return [f"{md}: {exc}"]
    for k in fm:
        if k not in ALLOWED:
            errs.append(f"unknown frontmatter field '{k}'")
    name = fm.get("name", "")
    if not name or len(name) > 64 or not NAME_RE.match(name):
        errs.append("name: 1-64 chars, lowercase letters, digits and single hyphens")
    if name != skill_dir.name:
        errs.append(f"name '{name}' must match directory '{skill_dir.name}'")
    desc = fm.get("description", "")
    if not desc or len(desc) > 1024:
        errs.append(f"description: required, max 1024 chars (has {len(desc)})")
    if "compatibility" in fm and not (1 <= len(fm["compatibility"]) <= 500):
        errs.append("compatibility: 1-500 chars")
    if "metadata" in fm and not isinstance(fm["metadata"], dict):
        errs.append("metadata: must be a mapping of string keys to string values")
    lines = body.count("\n") + 1
    prose = re.sub(r"```.*?```", "", body, flags=re.S)
    if lines > 500:
        errs.append(f"body has {lines} lines; keep SKILL.md under 500 and move detail to references/")
    for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", prose):
        if re.match(r"^[a-z]+://", target):
            continue
        if not (skill_dir / target).exists():
            errs.append(f"broken link: {target}")
    for target in set(re.findall(r"(?<![\w/.])((?:scripts|references|assets|examples)/[\w./-]+\.\w+)", prose)):
        if not (skill_dir / target).exists():
            errs.append(f"referenced file missing: {target}")
    return [f"{md.relative_to(ROOT)}: {e}" for e in errs]


def main() -> int:
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    errs = [e for s in skills for e in check(s)]
    for e in errs:
        print("ERROR", e)
    print(f"{len(skills)} skill(s) checked, {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
