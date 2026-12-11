import bz2
import csv
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(all(importlib.util.find_spec(p) for p in ("duckdb", "mwparserfromhell", "scipy")),
                     "Requires study and Vietnamese parser dependencies")
class VietnameseHistoricalStudyTests(unittest.TestCase):
    def test_historical_content_and_redirects_are_selected_by_page_id(self):
        from wikinav.vi_study import extract_archive
        xml = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
        <page><title>Tên cũ</title><ns>0</ns><id>4</id><revision><id>30</id>
        <timestamp>2026-04-30T12:00:00Z</timestamp><model>wikitext</model>
        <text>[[Đích của tháng 5|đọc thêm]]</text></revision></page>
        <page><title>Tên chuyển hướng</title><ns>0</ns><id>5</id><redirect title="Tên cũ"/></page>
        <page><title>Đích của tháng 5</title><ns>0</ns><id>7</id></page>
        <page><title>Thảo luận:Bài</title><ns>1</ns><id>8</id></page></mediawiki>"""
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            archive = folder / "archive.xml.bz2"
            archive.write_bytes(bz2.compress(xml.encode()))
            stats = extract_archive(archive, {4, 5, 6}, folder, "2026-05-01")
            self.assertEqual((stats["retained"], stats["redirects"], stats["absent"]), (1, [5], [6]))
            with (folder / "historical_cohort.csv").open() as f:
                row, = csv.DictReader(f)
            self.assertEqual((row["title"], row["revision"]), ("Tên cũ", "30"))
            with (folder / "archive_links.csv").open() as f:
                self.assertEqual(list(csv.DictReader(f)), [{"s":"4", "target_title":"Đích của tháng 5"}])
            with (folder / "archive_inventory.csv").open() as f:
                rows = {r["id"]:r for r in csv.DictReader(f)}
            self.assertEqual(set(rows), {"4", "5", "7"})
            self.assertEqual(rows["5"]["redirect"], "Tên cũ")

    def test_temporal_cutoff_rejects_future_revisions(self):
        from wikinav.vi_study import extract_archive
        xml = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
        <page><title>A</title><ns>0</ns><id>1</id><revision><id>2</id>
        <timestamp>2026-05-02T00:00:00Z</timestamp><model>wikitext</model>
        <text>[[B]]</text></revision></page></mediawiki>"""
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            archive = folder / "dump.bz2"
            archive.write_bytes(bz2.compress(xml.encode()))
            with self.assertRaisesRegex(ValueError, "after archival cutoff"):
                extract_archive(archive, {1}, folder, "2026-05-01")
