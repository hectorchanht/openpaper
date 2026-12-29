#!/usr/bin/env python3
"""site_integrity_test.py - pages, sitemap, allowlist and links agree with each other.

Reads the repo tree only: stdlib, no network, no Chrome.
Usage: python3 .smoke/site_integrity_test.py
"""
import glob
import importlib.util
import json
import os
import re
import sys
import unittest
import urllib.parse
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = "https://openpaper.dawnstudio.app"

spec = importlib.util.spec_from_file_location("check_site", os.path.join(HERE, "check-site.py"))
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

# Known bugs (found 2026-12-28): the source link swallowed the note after the URL, so it answers 404.
# Once a page is fixed its test reports "unexpected success": take the page off this list.
BROKEN_SOURCE_LINK = {"fusion-lh-threshold", "quantum-correlated-errors", "sleep-memory-interneurons"}


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


PAPERS = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "papers", "*.html")))
PAGES = {"/": "index.html", **{"/papers/" + s: "papers/%s.html" % s for s in PAPERS}}


def meta(doc, key):
    for tag, a in site.iter_tags(doc):
        if tag == "meta" and key in (a.get("property"), a.get("name")):
            return a.get("content", "").strip()
    return ""


def hrefs(doc):
    return [a["href"] for tag, a in site.iter_tags(doc) if tag in ("a", "link") and "href" in a]


def bad_external(doc):
    return [h for h in hrefs(doc) if h.startswith("http") and re.search(r"[^\x21-\x7e]", h)]


class SiteIntegrity(unittest.TestCase):
    def test_papers_exist(self):
        self.assertGreater(len(PAPERS), 0)

    def test_sitemap_lists_every_page_once(self):
        locs = [e.text.strip() for e in ET.fromstring(read("sitemap.xml").encode()).iter() if e.tag.endswith("}loc")]
        self.assertEqual(sorted(locs), sorted(BASE + p for p in PAGES))

    def test_robots_points_at_the_sitemap(self):
        self.assertIn("Sitemap: %s/sitemap.xml" % BASE, read("robots.txt"))

    def test_each_page_has_its_own_metadata(self):
        titles, descriptions = {}, {}
        for path, file in PAGES.items():
            with self.subTest(file):
                doc = read(file)
                title = re.search(r"<title>(.*?)</title>", doc, re.S).group(1).strip()
                desc = meta(doc, "description")
                self.assertTrue(title and desc)
                self.assertNotIn(title, titles)
                self.assertNotIn(desc, descriptions)
                titles[title] = descriptions[desc] = file
                self.assertEqual(meta(doc, "og:url"), BASE + path)
                self.assertTrue(meta(doc, "og:title"))
                self.assertEqual(meta(doc, "og:image"), BASE + "/og.png")

    def test_internal_links_and_assets_are_published_files(self):
        exclude = json.loads(read("_routes.json"))["exclude"]
        for file in PAGES.values():
            doc = read(file)
            for ref in set(hrefs(doc) + site.asset_refs(doc)):
                u = urllib.parse.urlparse(urllib.parse.urljoin(BASE + "/" + file, ref))
                if u.scheme not in ("http", "https") or "%s://%s" % (u.scheme, u.netloc) != BASE:
                    continue
                with self.subTest(file, ref=ref):
                    disk = PAGES.get(u.path) or urllib.parse.unquote(u.path).lstrip("/")
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, disk)), "no such file")
                    self.assertTrue(any(u.path.startswith(r[:-1]) if r.endswith("*") else u.path == r for r in exclude),
                                    "not on the _routes.json allowlist, so it answers 404")

    def test_manifest_icons_exist(self):
        icons = json.loads(read("site.webmanifest"))["icons"]
        self.assertTrue(icons)
        for icon in icons:
            with self.subTest(icon["src"]), open(os.path.join(ROOT, icon["src"].lstrip("/")), "rb") as f:
                body = f.read()
                size = site.image_size(body)
                if size:
                    self.assertIn("%dx%d" % size, icon["sizes"].split())

    def test_shared_chrome_covers_every_page(self):
        pages = [p if isinstance(p, str) else p["path"] for p in json.loads(read("dawn-chrome.json"))["pages"]]
        self.assertEqual(sorted(pages), sorted(PAGES.values()))


def link_test(file):
    def test(self):
        self.assertEqual(bad_external(read(file)), [], "text after the URL is inside the link")
    return test


# One test per page, so a known bug on one page cannot hide a new one on another.
for _file in PAGES.values():
    _slug = os.path.basename(_file)[:-5]
    _test = link_test(_file)
    setattr(SiteIntegrity, "test_external_links_clean_" + _slug.replace("-", "_"),
            unittest.expectedFailure(_test) if _slug in BROKEN_SOURCE_LINK else _test)


if __name__ == "__main__":
    unittest.main()
