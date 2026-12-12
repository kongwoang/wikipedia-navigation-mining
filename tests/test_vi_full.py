"""Compact XML fixtures for the full snapshot index. No dataset is required."""
import bz2
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def page(pid, title, text, extra="", ns=0):
    return (f"<page><title>{title}</title><ns>{ns}</ns><id>{pid}</id>{extra}"
            f"<revision><id>{pid+100}</id><timestamp>2026-04-01T12:00:00Z</timestamp>"
            f"<model>wikitext</model><text>{text}</text></revision></page>")


@unittest.skipUnless(all(importlib.util.find_spec(p) for p in ("duckdb", "mwparserfromhell", "scipy", "gensim")),
                     "Requires the study and corpus dependencies")
class FullSnapshotTests(unittest.TestCase):
    def test_multistream_index_and_graph(self):
        import duckdb
        from scripts import build_vi_full as full
        sections = ["<mediawiki><siteinfo>test</siteinfo>",
                    page(1, "A", "[[A]] [[B]] [[C]] [[B]] [[Unknown]]") +
                    page(2, "B", "redirect", '<redirect title="C"/>'),
                    page(3, "C", "Hà Nội") + page(4, "D", "other", ns=1), "</mediawiki>"]
        with tempfile.TemporaryDirectory() as folder, duckdb.connect() as db:
            tmp = Path(folder)
            dump = tmp / "test.bz2"
            dump.write_bytes(b"".join(bz2.compress(s.encode()) for s in sections))
            with patch.object(full, "DUMP", dump), patch.object(full, "WORK", tmp):
                spans = full.blocks()
                self.assertEqual(len(spans), 2)
                self.assertEqual(full.extract(0, spans), 2)
                self.assertEqual(full.extract(0, spans), 2)
                db.execute("CREATE TABLE titlemap AS FROM (VALUES ('A',1), ('B',3), ('C',3)) x(title,canonical)")
                db.execute("CREATE TABLE pages AS FROM (VALUES (2,3)) x(id,canonical)")
                db.execute("CREATE TABLE inventory AS FROM (VALUES (2,'B','C')) x(id,title,redirect)")
                db.execute("CREATE TABLE train AS FROM (VALUES (1,3,20)) x(s,t,n)")
                full.materialize(db, tmp, [tmp / "0000"])
                self.assertEqual(db.execute("SELECT * FROM graph").fetchall(), [(1,3,3,2)])
                self.assertEqual(db.execute("SELECT * FROM profiles ORDER BY page_id").fetchall(),
                                 [(1,1,0,1,20,20), (3,0,1,0,0,0)])
                with dump.open("rb") as stream:
                    self.assertEqual(full.article(db, stream, 3)["wikitext"], "Hà Nội")
                    with self.assertRaises(KeyError):
                        full.article(db, stream, 2)
