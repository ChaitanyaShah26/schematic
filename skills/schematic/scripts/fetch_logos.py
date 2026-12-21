#!/usr/bin/env python3
"""Find, prefetch and pin official technology logos for diagrams.

No logo files ship with the skill. Curated ids live in assets/logo-index.json
(upstream source, pinned version, brand colour, SHA-256). Files are downloaded
on first use, verified and cached (default ~/.cache/schematic/logos, override
with SCHEMATIC_LOGO_CACHE).

Usage:
  python3 scripts/fetch_logos.py list                      # curated ids and aliases
  python3 scripts/fetch_logos.py search TERM               # curated ids + upstream devicon / Simple Icons matches
  python3 scripts/fetch_logos.py prefetch [SPEC ...]       # warm the cache (all curated logos when no spec given)
  python3 scripts/fetch_logos.py vendor SPEC [...] --dir logos   # copy the logos a spec uses into a project folder
  python3 scripts/fetch_logos.py add ID --file PATH --license TEXT --source-url URL [--title T] [--dir logos]
  python3 scripts/fetch_logos.py cache-dir

Maintainers:
  python3 scripts/fetch_logos.py index-add ID (--devicon NAME [--variant V] | --simple-icons SLUG | --lucide NAME)
                                 --title T [--alias A ...] [--kind brand|generic]
  python3 scripts/fetch_logos.py verify                    # re-download every curated logo and check its hash

Trademarks remain the property of their owners.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schematic.logos import CDN, INDEX_FILE, LogoError, LogoLibrary, _http_get, cache_dir, sanitise_svg  # noqa: E402
from schematic.model import load_spec  # noqa: E402


def _spec_icons(paths: list[str]) -> tuple[list[str], list[Path]]:
    icons, dirs = [], []
    for p in paths:
        spec = load_spec(Path(p))
        base = Path(p).resolve().parent
        dirs += [base / d for d in spec.get("logo_dirs", [])]
        for item in spec.get("nodes", []) + spec.get("groups", []) + spec.get("participants", []):
            if item.get("icon"):
                icons.append(item["icon"])
            if item.get("kind") == "table" and not item.get("icon"):
                icons.append("table")
    return sorted(set(icons)), dirs


def _write_index(index: dict) -> None:
    logos = sorted(index["logos"], key=lambda e: e["id"])
    lines = ["{", '"$comment":' + json.dumps(index["$comment"]) + ",", '"pins":' + json.dumps(index["pins"]) + ",",
             '"licenses":' + json.dumps(index["licenses"]) + ",", '"logos":[']
    lines += [json.dumps(e, ensure_ascii=False) + ("," if i < len(logos) - 1 else "") for i, e in enumerate(logos)]
    INDEX_FILE.write_text("\n".join(lines + ["]", "}"]) + "\n", encoding="utf-8")


def cmd_list(args: argparse.Namespace) -> int:
    lib = LogoLibrary([Path(args.dir)] if args.dir else None)
    for e in lib.all_entries():
        alias = f"  (aliases: {', '.join(e['aliases'])})" if e.get("aliases") else ""
        print(f"{e.get('kind', 'brand'):8} {e['id']:<16} {e.get('title', '')}{alias}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    term = args.term.lower()
    lib = LogoLibrary()
    for e in lib.all_entries():
        if term in e["id"] or term in e.get("title", "").lower() or any(term in a for a in e.get("aliases", [])):
            print(f"curated       {e['id']:<28} {e.get('title', '')}")
    dev = json.loads(_http_get(f"{CDN}/gh/devicons/devicon@{lib.pins['devicon']}/devicon.json"))
    for d in dev:
        if term in d["name"] or any(term in a for a in d.get("altnames", [])):
            print(f"upstream      devicon:{d['name']:<20} variants={','.join(d['versions']['svg'])}")
    si = json.loads(_http_get(f"{CDN}/npm/simple-icons@{lib.pins['simple-icons']}/data/simple-icons.json"))
    for s in si:
        slug = s.get("slug", "")
        if term in slug or term in s["title"].lower():
            print(f"upstream      si:{slug:<25} #{s['hex']}  {s['title']}")
    print("\nUse a curated id when one exists. Otherwise use the upstream reference as the icon value, "
          "or ask a maintainer to add it with index-add.")
    return 0


def _load_all(lib: LogoLibrary, names: list[str]) -> list[str]:
    errors: list[str] = []

    def one(name: str) -> None:
        try:
            lib.check(name)
        except (LogoError, ValueError) as exc:
            errors.append(f"{name}: {exc}")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(one, names))
    return errors


def cmd_prefetch(args: argparse.Namespace) -> int:
    if args.specs:
        names, dirs = _spec_icons(args.specs)
        lib = LogoLibrary(dirs)
    else:
        lib = LogoLibrary()
        names = [e["id"] for e in lib.all_entries()]
    errors = _load_all(lib, names)
    for e in errors:
        print("error:", e, file=sys.stderr)
    print(f"{len(names) - len(errors)} logo(s) ready in {cache_dir()}")
    return 1 if errors else 0


def cmd_vendor(args: argparse.Namespace) -> int:
    names, dirs = _spec_icons(args.specs)
    lib = LogoLibrary(dirs)
    dest = Path(args.dir)
    dest.mkdir(parents=True, exist_ok=True)
    catalog = {"logos": []}
    for name in names:
        e = lib.entry(name)
        (dest / f"{e['id']}.svg").write_text(lib.svg(name) + "\n", encoding="utf-8")
        lic = lib.licenses.get(e.get("source", ""), [e.get("license", ""), e.get("upstream", "")])
        catalog["logos"].append({"id": e["id"], "title": e.get("title", e["id"]), "aliases": [name] if name != e["id"] else [],
                                 "source": e.get("source"), "license": lic[0], "upstream": lic[1]})
    (dest / "catalog.json").write_text(json.dumps(catalog, indent=1) + "\n", encoding="utf-8")
    print(f"vendored {len(names)} logo(s) into {dest} (add \"logo_dirs\": [\"{dest}\"] to the spec)")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    dest = Path(args.dir)
    dest.mkdir(parents=True, exist_ok=True)
    svg = sanitise_svg(Path(args.file).read_text(encoding="utf-8"))
    (dest / f"{args.id}.svg").write_text(svg + "\n", encoding="utf-8")
    cat_file = dest / "catalog.json"
    catalog = json.loads(cat_file.read_text(encoding="utf-8")) if cat_file.exists() else {"logos": []}
    catalog["logos"] = [e for e in catalog["logos"] if e["id"] != args.id] + [
        {"id": args.id, "title": args.title or args.id, "source": "local", "license": args.license,
         "upstream": args.source_url}]
    cat_file.write_text(json.dumps(catalog, indent=1) + "\n", encoding="utf-8")
    print(f"added {args.id} -> {dest / (args.id + '.svg')}")
    return 0


def cmd_index_add(args: argparse.Namespace) -> int:
    index = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    source, name = next((s, n) for s, n in (("devicon", args.devicon), ("simple-icons", args.simple_icons),
                                            ("lucide", args.lucide)) if n)
    entry = {"id": args.id, "title": args.title, "kind": args.kind or ("generic" if source == "lucide" else "brand"),
             "source": source, "name": name}
    if source == "devicon" and args.variant != "original":
        entry["variant"] = args.variant
    if args.alias:
        entry["aliases"] = args.alias
    lib = LogoLibrary()
    if source == "simple-icons":
        entry["color"] = lib._brand_color(name)
    raw = _http_get(lib.url(entry))
    sanitise_svg(raw.decode("utf-8"))  # reject unusable files before they enter the index
    entry["sha256"] = hashlib.sha256(raw).hexdigest()
    index["logos"] = [e for e in index["logos"] if e["id"] != args.id] + [entry]
    _write_index(index)
    print(f"indexed {args.id} ({source}:{name})")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    lib = LogoLibrary()
    entries = [e for e in lib.all_entries()]

    def one(e: dict) -> str | None:
        raw = _http_get(lib.url(e))
        if hashlib.sha256(raw).hexdigest() != e.get("sha256"):
            return f"{e['id']}: upstream bytes differ from the recorded sha256"
        try:
            sanitise_svg(raw.decode("utf-8"))
        except ValueError as exc:
            return f"{e['id']}: {exc}"
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        problems = [p for p in pool.map(one, entries) if p]
    for p in problems:
        print("error:", p, file=sys.stderr)
    print(f"{len(entries) - len(problems)}/{len(entries)} curated logos verified")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--dir")
    sub.add_parser("search").add_argument("term")
    sub.add_parser("prefetch").add_argument("specs", nargs="*")
    p = sub.add_parser("vendor")
    p.add_argument("specs", nargs="+")
    p.add_argument("--dir", default="logos")
    p = sub.add_parser("add")
    p.add_argument("id")
    p.add_argument("--file", required=True)
    p.add_argument("--license", required=True)
    p.add_argument("--source-url", dest="source_url", required=True)
    p.add_argument("--title")
    p.add_argument("--dir", default="logos")
    p = sub.add_parser("index-add")
    p.add_argument("id")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--devicon")
    g.add_argument("--simple-icons", dest="simple_icons")
    g.add_argument("--lucide")
    p.add_argument("--variant", default="original")
    p.add_argument("--title", required=True)
    p.add_argument("--alias", action="append")
    p.add_argument("--kind", choices=["brand", "generic"])
    sub.add_parser("verify")
    sub.add_parser("cache-dir")
    args = ap.parse_args(argv)
    if args.cmd == "cache-dir":
        print(cache_dir())
        return 0
    handlers = {"list": cmd_list, "search": cmd_search, "prefetch": cmd_prefetch, "vendor": cmd_vendor,
                "add": cmd_add, "index-add": cmd_index_add, "verify": cmd_verify}
    try:
        return handlers[args.cmd](args)
    except LogoError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
