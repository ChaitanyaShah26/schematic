#!/usr/bin/env python3
"""Build dist/schematic.zip: the skill folder only, deterministic (sorted entries, fixed timestamps).

Upload the zip in Claude (Settings > Capabilities > Skills) or attach it to a GitHub release.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "schematic"
SKIP = {"__pycache__", ".DS_Store"}


def main() -> int:
    src = ROOT / "skills" / NAME
    out = ROOT / "dist" / f"{NAME}.zip"
    out.parent.mkdir(exist_ok=True)
    files = sorted(p for p in src.rglob("*") if p.is_file() and not SKIP.intersection(p.parts) and p.suffix != ".pyc")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            info = zipfile.ZipInfo(str(Path(NAME) / p.relative_to(src)), date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if p.suffix in (".py", ".sh") else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, p.read_bytes())
    print(f"wrote {out} ({len(files)} files, {out.stat().st_size // 1024} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
