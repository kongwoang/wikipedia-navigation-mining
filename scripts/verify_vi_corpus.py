"""Check the corpus index, graph and locally available text archives without network access."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from wikinav.utils import file_digest


def verify(folder, require_text=False):
    manifest = json.loads((folder / "manifest.json").read_text())
    optional = {"articles.jsonl.gz", "html_articles.jsonl.gz"} if not require_text else set()
    for name, item in manifest["files"].items():
        p = folder / name
        if name in optional and not p.exists():
            continue
        if p.stat().st_size != item["bytes"] or file_digest(p) != item["sha256"]:
            raise ValueError(f"File differs from manifest: {name}")

    with (folder / "pages.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    pages = {r["page_id"]:r for r in rows}
    html_ids = {pid for pid,r in pages.items() if r["has_html"] == "True"}
    if len(pages) != len(rows) or len(pages) != manifest["source_pages"] or len(html_ids) != manifest["html_pages"]:
        raise ValueError("Unexpected source or HTML panel size")
    if len({r["revision"] for r in rows}) != len(rows) or len({r["title"] for r in rows}) != len(rows):
        raise ValueError("Repeated revision or article title")

    for name, allowed, prefix in [("links.csv.gz", set(pages), "source"), ("html_links.csv.gz", html_ids, "html")]:
        counts, internal, occurrences = Counter(), Counter(), 0
        seen_sources, current, previous_title = set(), None, None
        with gzip.open(folder / name, "rt", encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                pid, title, target = row["source_page_id"], row["target_title"], row["target_page_id"]
                n = int(row["occurrences"])
                if pid not in allowed or title == pages[pid]["title"] or not title or n <= 0:
                    raise ValueError(f"Invalid edge in {name}")
                if pid != current:
                    if pid in seen_sources:
                        raise ValueError(f"Noncontiguous source {pid}")
                    current, previous_title = pid, None
                    seen_sources.add(pid)
                if previous_title is not None and title <= previous_title:
                    raise ValueError(f"Duplicate or unsorted edge for {pid}")
                previous_title = title
                counts[pid] += 1
                occurrences += n
                if target:
                    if target not in pages or title != pages[target]["title"]:
                        raise ValueError(f"Target ID/title mismatch: {target}")
                    internal[pid] += 1
        expected = manifest["counts"]
        internal_key = "internal_edges" if prefix == "source" else "html_internal_edges"
        if (sum(counts.values()), sum(internal.values()), occurrences) != (
            expected[prefix + "_edges"], expected[internal_key], expected[prefix + "_occurrences"]
        ):
            raise ValueError(f"Graph totals differ for {name}")
        if prefix == "source" and any((counts[k], internal[k]) != (int(v["outgoing_titles"]), int(v["in_corpus_targets"]))
                                       for k,v in pages.items()):
            raise ValueError("Index and graph disagree on per-source degree")

    checked = []
    for name, allowed in [("articles.jsonl.gz", set(pages)), ("html_articles.jsonl.gz", html_ids)]:
        path = folder / name
        if not path.exists() and name in optional:
            continue
        seen = set()
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                pid = str(row["page_id"])
                if pid in seen or pid not in allowed or str(row["revision"]) != pages[pid]["revision"]:
                    raise ValueError(f"Invalid text/revision identity in {name}")
                if row["title"] != pages[pid]["title"] or row["revision_url"] != pages[pid]["revision_url"]:
                    raise ValueError(f"Attribution mismatch in {name}")
                if name == "articles.jsonl.gz":
                    if hashlib.sha256(row["wikitext"].encode()).hexdigest() != pages[pid]["wikitext_sha256"]:
                        raise ValueError(f"Changed source text for {pid}")
                elif not row["text"].strip():
                    raise ValueError(f"Empty HTML text for {pid}")
                seen.add(pid)
        if seen != allowed:
            raise ValueError(f"Missing articles in {name}")
        checked.append(name)
    return dict(verified=True, pages=len(rows), html_panel=len(html_ids), text_archives_checked=checked)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path("data/corpora/viwiki-10000"))
    parser.add_argument("--require-text", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(args.folder, args.require_text), indent=2))
