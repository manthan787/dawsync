"""Ensure the static Pages site works under a repository URL such as /dawsync/."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest


SITE = Path(__file__).resolve().parents[1] / "site"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.references = []
        self.panels = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if "aria-controls" in attrs:
            self.panels.append(attrs["aria-controls"])
        for key in ("href", "src"):
            url = attrs.get(key, "")
            if url.startswith("#"):
                self.references.append(url[1:])
            elif url and not url.startswith("https://"):
                self.assets.append(url)


class SiteTests(unittest.TestCase):
    def test_buttons_and_fragments_resolve_uniquely(self):
        page = Page()
        page.feed((SITE / "index.html").read_text(encoding="utf-8"))
        self.assertCountEqual(page.panels, ["ableton", "logic", "reaper"])
        for target in page.references + page.panels:
            self.assertEqual(page.ids[target], 1, target)

    def test_site_assets_are_relative_and_present(self):
        page = Page()
        page.feed((SITE / "index.html").read_text(encoding="utf-8"))
        for relative in page.assets:
            asset = (SITE / relative).resolve()
            self.assertTrue(asset.is_relative_to(SITE) and asset.is_file(), relative)
