import importlib.util
from types import SimpleNamespace
import unittest

from wikinav.vi_corpus import neighbours, resolve
from wikinav.vi_revisions import revision_batch


class VietnameseCorpusTests(unittest.TestCase):
    def test_frontier_rotates_between_seeds_and_removes_shared_targets(self):
        seeds = [
            {"api": {"title": "Phở"}, "html": {"body_targets": ["A", "B", "Trà"]}},
            {"api": {"title": "Trà"}, "html": {"body_targets": ["C", "D", "B"]}},
        ]
        items = list(neighbours(seeds))
        self.assertEqual(set(title for _, title in items), set("ABCD"))
        self.assertEqual(len(items), 4)
        self.assertEqual({name for name, _ in items[:2]}, {"Phở", "Trà"})

    def test_redirect_resolution_retains_the_original_discovery_title(self):
        query = {"normalized": [{"from": "bài_X", "to": "Bài X"}],
                 "redirects": [{"from": "Bài X", "to": "Bài Y"}],
                 "pages": [{"pageid": 2, "ns": 0, "lastrevid": 4, "title": "Bài Y"}]}
        client = SimpleNamespace(api=lambda **kwargs: ({"query": query}, {"sha256": "hash"}))
        matched, missing = resolve(client, [("Phở", "bài_X"), ("Trà", "Trang thiếu")])
        self.assertEqual((matched[1], matched[2]["pageid"]), ("bài_X", 2))
        self.assertIsNone(missing[2])

    def test_revisions_keep_the_capture_that_contains_each_article(self):
        def page(n):
            return {"pageid": n, "title": str(n), "ns": 0,
                    "revisions": [{"revid": n + 10, "timestamp": "2026-12-08T00:00:00Z",
                                   "slots": {"main": {"contentmodel": "wikitext", "content": "Bài"}}}]}
        responses = iter([
            ({"query": {"pages": [page(1)]}, "continue": {"rvcontinue": "next"}},
             {"sha256": "a", "url": "url1", "fetched_at": "first"}),
            ({"query": {"pages": [page(2), {"ns": 0, "missing": True}]}},
             {"sha256": "b", "url": "url2", "fetched_at": "second"}),
        ])
        pages, _ = revision_batch(SimpleNamespace(api=lambda **kwargs: next(responses)), titles="1|2")
        self.assertEqual([r["response_sha256"] for r in pages.values()], ["a", "b"])

    @unittest.skipUnless(importlib.util.find_spec("mwparserfromhell"), "Install requirements-vi-corpus.lock")
    def test_source_links_keep_formatted_text_and_exclude_templates_refs_and_namespaces(self):
        from wikinav.vi_export import source_links
        text = ("''[[hà_Nội#Lịch sử|Hà Nội]]'' [[Hà Nội]] [[:Thể loại:Địa lý]] "
                "{{chú thích|[[A]]}} <ref>[[B]]</ref> [[en:City]] [[#Đầu]] [[Trà]]")
        self.assertEqual(source_links(text, {"thể loại", "en"}), {"Hà Nội": 2, "Trà": 1})
