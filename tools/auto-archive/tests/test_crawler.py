from __future__ import annotations

import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import crawler


class ArchiveCrawlerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        args = Namespace(
            start_url="https://webngayxua.blogspot.com/",
            output=self.temp.name,
            delay=0,
            max_pages=100,
            max_assets=100,
            max_file_mb=5,
            seed_file="",
            seed_file_extra="",
        )
        self.bot = crawler.ArchiveCrawler(args)

    def tearDown(self):
        try:
            self.bot.db.close()
        finally:
            self.temp.cleanup()

    def test_normalize_url_removes_tracking_and_fragment(self):
        result = crawler.normalize_url(
            "HTTP://WebNgayXua.Blogspot.com/2018/09/a.html?utm_source=x&b=2#top"
        )
        self.assertEqual(
            result,
            "http://webngayxua.blogspot.com/2018/09/a.html?b=2",
        )

    def test_image_library_seed_pages_are_prioritized(self):
        self.bot.seed()
        seeded = [item[2] for item in self.bot.pages]
        self.assertIn(
            "https://webngayxua.blogspot.com/2018/09/girl-xinh-8x.html",
            seeded,
        )
        self.assertIn(
            "https://webngayxua.blogspot.com/2018/09/hinhaogiac.html",
            seeded,
        )
        self.assertTrue(all(item[0] == 0 for item in self.bot.pages if "girl-" in item[2] or "hinh" in item[2]))

    def test_img_without_extension_is_queued_as_image(self):
        html = b'''<!doctype html><html><head></head><body>
        <img src="https://images.example.test/photo?id=123">
        <a href="https://outside.example.test/private-page.html">external page</a>
        <a href="/2018/09/ca-dao-vui.html">internal page</a>
        </body></html>'''
        self.bot.parse_document(html, "text/html", "https://webngayxua.blogspot.com/source.html")
        self.assertTrue(
            any(item[1] == "https://images.example.test/photo?id=123" for item in self.bot.images)
        )
        self.assertTrue(
            any(item[2] == "https://webngayxua.blogspot.com/2018/09/ca-dao-vui.html" for item in self.bot.pages)
        )
        self.assertFalse(any("outside.example.test" in item[2] for item in self.bot.pages))

    def test_txt_legacy_image_manifest_is_parsed(self):
        text = b'''Old gallery list
        https://cdn.example.test/photo-01.gif
        https://cdn.example.test/photo-02.jpg
        <img src="https://cdn.example.test/no-extension?id=7">
        '''
        self.bot.parse_text_manifest(
            text,
            "https://old-host.example.test/gallery/list.txt",
            "https://webngayxua.blogspot.com/2018/09/gallery.html",
        )
        queued = {item[1] for item in self.bot.images}
        self.assertIn("https://cdn.example.test/photo-01.gif", queued)
        self.assertIn("https://cdn.example.test/photo-02.jpg", queued)
        self.assertIn("https://cdn.example.test/no-extension?id=7", queued)

    def test_external_html_pages_are_not_crawled(self):
        self.bot.push_page("https://another-site.example.test/index.html")
        self.assertEqual(self.bot.pages, [])

    def test_asset_path_uses_content_type_when_no_extension(self):
        path = crawler.safe_rel_path(
            "https://images.example.test/photo?id=1",
            "asset",
            "webngayxua.blogspot.com",
            "image/jpeg",
        )
        self.assertTrue(path.as_posix().endswith(".jpg"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
