"""Logo library: resolve, download, verify, sanitise and embed technology logos.

No logo files ship with the skill. ``assets/logo-index.json`` lists curated ids
(aliases, preferred upstream source, brand colour and the SHA-256 of the
upstream file). On first use a logo is downloaded from its pinned upstream
release, checked against that hash and kept in a local cache, so every machine
embeds byte-identical marks and the repository never grows with image files.

Resolution order for an ``icon`` value:
  1. project logo folders listed in the spec's ``logo_dirs`` (``<id>.svg``)
  2. a curated id or alias from ``logo-index.json``
  3. an explicit upstream reference: ``si:<slug>``, ``devicon:<name>[:<variant>]``
     or ``lucide:<name>`` (pinned version; not hash-checked, so prefer 1 or 2
     for logos you rely on)
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]
INDEX_FILE = SKILL_ROOT / "assets" / "logo-index.json"
CDN = "https://cdn.jsdelivr.net"
GENERIC_STROKE = "#5c5850"
_UNSAFE_TAGS = ("script", "foreignObject", "iframe", "object", "embed")
_PREFIX = {"si": "simple-icons", "simple-icons": "simple-icons", "devicon": "devicon", "lucide": "lucide"}


class LogoError(LookupError):
    """Raised when a logo id cannot be resolved (never silently replaced)."""


def cache_dir() -> Path:
    if os.environ.get("SCHEMATIC_LOGO_CACHE"):
        return Path(os.environ["SCHEMATIC_LOGO_CACHE"]).expanduser()
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return Path(base) / "schematic" / "logos"


def offline() -> bool:
    return os.environ.get("SCHEMATIC_OFFLINE", "") not in ("", "0", "false")


def sanitise_svg(svg: str, fill: str | None = None, stroke: str | None = None) -> str:
    """Return a safe, self-contained SVG string.

    Removes the XML prolog, comments, scripts, event handlers and external
    references. ``fill`` colours single-colour marks; ``stroke`` replaces
    ``currentColor`` in outline icons.
    """
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>", "", svg, flags=re.I)
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    for tag in _UNSAFE_TAGS:
        svg = re.sub(rf"<{tag}\b.*?</{tag}>", "", svg, flags=re.S | re.I)
        svg = re.sub(rf"<{tag}\b[^>]*/>", "", svg, flags=re.I)
    svg = re.sub(r"\son[a-zA-Z]+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg)
    svg = re.sub(r"(xlink:href|href)\s*=\s*\"(?!#|data:)[^\"]*\"", "", svg)
    if stroke:
        svg = svg.replace("currentColor", stroke)
    if fill and "fill=" not in svg.split(">", 1)[0]:
        svg = re.sub(r"<svg\b", f'<svg fill="{fill}"', svg, count=1)
    svg = svg.strip()
    ET.fromstring(svg)  # raises ParseError on malformed input
    if "viewBox" not in svg.split(">", 1)[0]:
        raise ValueError("logo SVG has no viewBox; it cannot be scaled safely")
    return svg


def _http_get(url: str, attempts: int = 3) -> bytes:
    last: Exception | None = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "schematic-logo-fetcher"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 404:
                raise LogoError(f"upstream has no file at {url}") from exc
            last = exc
            time.sleep(1.0 * (i + 1))
    raise LogoError(f"download failed: {url} ({last}). Connect to the network once, or add the SVG to a "
                    "project logo folder (references/logos.md).")


class LogoLibrary:
    """Looks up logos by id or alias across project dirs, then the curated index."""

    def __init__(self, extra_dirs: list[Path] | None = None, index_file: Path = INDEX_FILE) -> None:
        self.dirs = [Path(d).resolve() for d in (extra_dirs or [])]
        index = json.loads(index_file.read_text(encoding="utf-8"))
        self.pins: dict[str, str] = index["pins"]
        self.licenses: dict[str, list[str]] = index.get("licenses", {})
        self._alias: dict[str, dict] = {}
        for entry in index["logos"]:
            for key in [entry["id"], *entry.get("aliases", [])]:
                self._alias[key.lower()] = entry
        self._local: dict[str, tuple[Path, dict]] = {}
        for d in reversed(self.dirs):  # earlier dirs override later ones
            for entry in self._project_catalog(d):
                for key in [entry["id"], *entry.get("aliases", [])]:
                    self._local[key.lower()] = (d, entry)
        self._cache: dict[str, str] = {}
        self._colors: dict[str, str] | None = None

    # ------------------------------------------------------------- lookup
    @staticmethod
    def _project_catalog(d: Path) -> list[dict]:
        cat = d / "catalog.json"
        if cat.exists():
            return json.loads(cat.read_text(encoding="utf-8")).get("logos", [])
        return [{"id": p.stem, "title": p.stem, "source": "local"} for p in sorted(d.glob("*.svg"))]

    def entry(self, name: str) -> dict:
        key = name.lower()
        if key in self._local:
            return self._local[key][1]
        if key in self._alias:
            return self._alias[key]
        prefix, _, rest = name.partition(":")
        if rest and prefix.lower() in _PREFIX:
            source = _PREFIX[prefix.lower()]
            nm, _, variant = rest.partition(":")
            entry = {"id": re.sub(r"[^a-z0-9-]", "-", name.lower()), "title": nm, "source": source, "name": nm,
                     "kind": "generic" if source == "lucide" else "brand"}
            if variant:
                entry["variant"] = variant
            return entry
        raise LogoError(
            f"unknown logo '{name}'. Run `python3 scripts/fetch_logos.py search {name}` and use the curated id, "
            "or reference upstream directly (si:<slug>, devicon:<name>, lucide:<name>); see references/logos.md."
        )

    def title(self, name: str) -> str:
        return self.entry(name).get("title", name)

    def all_entries(self) -> list[dict]:
        seen, out = set(), []
        for entry in [e for _, e in self._local.values()] + list(self._alias.values()):
            if entry["id"] not in seen:
                seen.add(entry["id"])
                out.append(entry)
        return sorted(out, key=lambda e: (e.get("kind", "brand"), e["id"]))

    # ------------------------------------------------------------- fetching
    def url(self, entry: dict) -> str:
        src, name = entry["source"], entry["name"]
        if src == "devicon":
            variant = entry.get("variant", "original")
            return f"{CDN}/gh/devicons/devicon@{self.pins['devicon']}/icons/{name}/{name}-{variant}.svg"
        if src == "simple-icons":
            return f"{CDN}/npm/simple-icons@{self.pins['simple-icons']}/icons/{name}.svg"
        if src == "lucide":
            return f"{CDN}/npm/lucide-static@{self.pins['lucide-static']}/icons/{name}.svg"
        raise LogoError(f"logo source '{src}' cannot be downloaded")

    def _cache_path(self, entry: dict) -> Path:
        pin = self.pins["lucide-static" if entry["source"] == "lucide" else entry["source"]]
        variant = f"-{entry['variant']}" if entry.get("variant") else ""
        return cache_dir() / f"{entry['source']}@{pin}" / f"{entry['name']}{variant}.svg"

    def raw(self, entry: dict) -> bytes:
        """Upstream bytes for an index or upstream entry: cache first, then a verified download."""
        path = self._cache_path(entry)
        if path.exists():
            data = path.read_bytes()
            if self._hash_ok(entry, data):
                return data
            path.unlink()  # corrupted or tampered cache entry: fetch again
        if offline():
            raise LogoError(f"logo '{entry['id']}' is not cached and SCHEMATIC_OFFLINE is set. "
                            "Run `fetch_logos.py prefetch` while online.")
        data = _http_get(self.url(entry))
        if not self._hash_ok(entry, data):
            raise LogoError(f"logo '{entry['id']}': downloaded file does not match the sha256 in logo-index.json "
                            f"({self.url(entry)}). Refusing to embed it.")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
        return data

    @staticmethod
    def _hash_ok(entry: dict, data: bytes) -> bool:
        want = entry.get("sha256")
        return not want or hashlib.sha256(data).hexdigest() == want

    def _brand_color(self, slug: str) -> str:
        if self._colors is None:
            meta = Path(cache_dir() / f"simple-icons@{self.pins['simple-icons']}" / "_colors.json")
            if not meta.exists():
                if offline():
                    raise LogoError("simple-icons colours are not cached; run fetch_logos.py prefetch online")
                data = json.loads(_http_get(f"{CDN}/npm/simple-icons@{self.pins['simple-icons']}/data/simple-icons.json"))
                meta.parent.mkdir(parents=True, exist_ok=True)
                meta.write_text(json.dumps({i["slug"]: "#" + i["hex"] for i in data if "slug" in i}), encoding="utf-8")
            self._colors = json.loads(meta.read_text(encoding="utf-8"))
        return self._colors.get(slug, "#1c1b19")

    def svg(self, name: str) -> str:
        """Sanitised SVG markup for a logo id, alias or upstream reference."""
        key = name.lower()
        if key in self._local:
            d, entry = self._local[key]
            p = d / f"{entry['id']}.svg"
            if not p.exists():
                raise LogoError(f"logo '{name}' is listed in {d / 'catalog.json'} but {p.name} is missing")
            return sanitise_svg(p.read_text(encoding="utf-8"))
        entry = self.entry(name)
        text = self.raw(entry).decode("utf-8")
        if entry["source"] == "simple-icons":
            return sanitise_svg(text, fill=entry.get("color") or self._brand_color(entry["name"]))
        if entry["source"] == "lucide":
            return sanitise_svg(text, stroke=GENERIC_STROKE)
        return sanitise_svg(text)

    def check(self, name: str) -> None:
        """Resolve and load a logo now, so spec errors surface before rendering."""
        self.data_uri(name)

    def data_uri(self, name: str) -> str:
        key = name.lower()
        if key not in self._cache:
            svg = self.svg(name)
            self._cache[key] = f"data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"
        return self._cache[key]
