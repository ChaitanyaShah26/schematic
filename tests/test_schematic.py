"""Tests for the schematic renderer. Run: python3 -m unittest discover -s tests -v"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "schematic"
sys.path.insert(0, str(SKILL / "scripts"))

import build_diagram  # noqa: E402
from schematic import chrome  # noqa: E402
from schematic.logos import LogoError, LogoLibrary, sanitise_svg  # noqa: E402
from schematic.model import SpecError, parse_graph  # noqa: E402

EXAMPLES = sorted((SKILL / "examples").glob("*.json"))


def has_browser() -> bool:
    try:
        chrome.find_browser()
        return True
    except chrome.BrowserNotFound:
        return False


class SpecValidation(unittest.TestCase):
    def test_reports_every_problem_with_a_path(self):
        spec = {"id": "x", "title": "t", "nodes": [{"id": "a", "label": "A"}, {"id": "a", "label": "B", "status": "maybe"}],
                "edges": [{"from": "a", "to": "missing", "kind": "teleport"}]}
        with self.assertRaises(SpecError) as ctx:
            parse_graph(spec, Path("."))
        text = "\n".join(ctx.exception.problems)
        self.assertIn("$.nodes[1].id: duplicate id 'a'", text)
        self.assertIn("$.nodes[1].status", text)
        self.assertIn("$.edges[0].to: unknown node 'missing'", text)
        self.assertIn("$.edges[0].kind", text)

    def test_unknown_logo_fails_loudly(self):
        with self.assertRaises(LogoError):
            LogoLibrary().check("definitely-not-a-logo")


class Logos(unittest.TestCase):
    def test_aliases_resolve(self):
        lib = LogoLibrary()
        self.assertEqual(lib.entry("postgres")["id"], "postgresql")
        self.assertEqual(lib.entry("k8s")["id"], "kubernetes")

    def test_no_logo_files_are_stored_in_the_skill(self):
        self.assertEqual(list((SKILL / "assets").rglob("*.svg")), [])

    def test_every_index_entry_is_pinned_and_licensed(self):
        index = json.loads((SKILL / "assets" / "logo-index.json").read_text())
        ids = set()
        for e in index["logos"]:
            self.assertNotIn(e["id"], ids)
            ids.add(e["id"])
            self.assertRegex(e["sha256"], r"^[0-9a-f]{64}$", e["id"])
            self.assertIn(e["source"], index["licenses"], e["id"])
            if e["source"] == "simple-icons":
                self.assertRegex(e.get("color", ""), r"^#[0-9a-fA-F]{6}$", e["id"])

    def test_upstream_references_parse(self):
        e = LogoLibrary().entry("devicon:denojs:plain")
        self.assertEqual((e["source"], e["name"], e["variant"]), ("devicon", "denojs", "plain"))
        self.assertEqual(LogoLibrary().entry("si:temporal")["source"], "simple-icons")

    def test_tampered_cache_is_rejected_offline(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
                os.environ, {"SCHEMATIC_LOGO_CACHE": tmp, "SCHEMATIC_OFFLINE": "1"}):
            lib = LogoLibrary()
            entry = lib.entry("python")
            path = lib._cache_path(entry)
            path.parent.mkdir(parents=True)
            path.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')
            with self.assertRaises(LogoError):
                lib.svg("python")
            self.assertFalse(path.exists())

    def test_project_folder_overrides_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "python.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 4"><path d="M0 0h4v4z"/></svg>')
            self.assertIn('viewBox="0 0 4 4"', LogoLibrary([Path(tmp)]).svg("python"))

    def test_sanitiser_strips_active_content(self):
        dirty = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" onload="x()">'
                 '<script>alert(1)</script><a href="https://evil.example"><path d="M0 0"/></a></svg>')
        clean = sanitise_svg(dirty)
        self.assertNotIn("script", clean)
        self.assertNotIn("onload", clean)
        self.assertNotIn("evil.example", clean)


class Rendering(unittest.TestCase):
    def test_examples_render_deterministically(self):
        for spec in EXAMPLES:
            with self.subTest(spec=spec.name):
                first = build_diagram.make_renderers(spec)[1]("light").render()
                second = build_diagram.make_renderers(spec)[1]("light").render()
                self.assertEqual(hashlib.sha256(first.encode()).hexdigest(), hashlib.sha256(second.encode()).hexdigest())
                self.assertTrue(first.startswith("<svg"))
                self.assertNotRegex(first, r'href="https?://')

    def test_viewer_is_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_diagram.build(EXAMPLES[0], Path(tmp), {"svg", "html"}, ["light"], 1, False, lint=False)
            html = next(Path(tmp).glob("*.html")).read_text()
            self.assertIn('id="svg-light"', html)
            self.assertIn('id="svg-dark"', html)
            self.assertIsNone(re.search(r'<(script|link|img)[^>]+(src|href)="https?://', html))

    @unittest.skipUnless(has_browser(), "no Chromium-family browser")
    def test_examples_are_lint_clean_and_export_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            for spec in EXAMPLES:
                with self.subTest(spec=spec.name):
                    status = build_diagram.build(spec, Path(tmp), {"svg", "png", "html"}, ["light"], 1, False, lint=True)
                    self.assertEqual(status, 0)
            self.assertEqual(len(list(Path(tmp).glob("*.png"))), len(EXAMPLES))


if __name__ == "__main__":
    unittest.main()
