"""Export the Vietnamese corpus offline from checksummed API and HTML responses."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import gzip
from hashlib import sha256
from html import unescape
import io
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import mwparserfromhell as mw
from mwparserfromhell.nodes import Heading, Tag, Wikilink

from .crawl import title_key
from .utils import file_digest, write_json
from .vi_revisions import canonical, panel_html, raw_body


def source_links(source, prefixes):
    counts = Counter()
    pending = [mw.parse(source)]
    while pending:
        code = pending.pop()
        for node in code.nodes:
            if isinstance(node, Wikilink):
                target = title_key(unescape(str(node.title)).split("#", 1)[0].strip().lstrip(":"))
                if not target or any(c in target for c in "{}[]<>|"):
                    continue
                if ":" in target and target.split(":", 1)[0].casefold() in prefixes:
                    continue
                counts[target[0].upper() + target[1:]] += 1
            elif isinstance(node, Heading):
                pending.append(node.title)
            elif isinstance(node, Tag) and node.contents and str(node.tag).strip().lower() not in {
                "ref", "references", "gallery", "nowiki", "code", "pre", "math", "syntaxhighlight", "source",
                "templatedata", "timeline", "score", "graph", "mapframe", "maplink",
            }:
                pending.append(node.contents)
    return counts


@contextmanager
def compressed_text(path):
    with path.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=5) as binary:
        with io.TextIOWrapper(binary, encoding="utf-8", newline="") as text:
            yield text


def write_edges(writer, page, counts, aliases, by_title):
    resolved = Counter()
    for title, n in counts.items():
        resolved[canonical(title, aliases)] += n
    resolved.pop(page["title"], None)
    internal = []
    for title, n in sorted(resolved.items()):
        target_id = by_title.get(title)
        writer.writerow([page["page_id"], title, target_id, n])
        if target_id:
            internal.append(target_id)
    return len(resolved), internal, sum(resolved.values())


def json_line(stream, record):
    stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def build(raw, out):
    panel = json.loads((raw / "selection.json").read_text())
    manifest = json.loads((raw / "revisions.json").read_text())
    if manifest["panel_sha256"] != file_digest(raw / "selection.json"):
        raise ValueError("Changed HTML panel manifest")
    pages, aliases = manifest["pages"], manifest["aliases"]
    panel_by_id = {r["page_id"]: r for r in panel["pages"]}
    by_title = {r["title"]: r["page_id"] for r in pages}
    by_id = {r["page_id"]:r for r in pages}
    if len(by_title) != len(by_id) or len(by_id) != manifest["requested_pages"] or len(by_id) != len(pages):
        raise ValueError("Unexpected number of distinct pages")
    if {r["page_id"] for r in pages if r["has_html"]} != set(panel_by_id):
        raise ValueError("Incomplete HTML panel")
    namespaces = set(panel["namespaces"])
    prefixes = namespaces | set(manifest["interwiki_prefixes"])
    batches = defaultdict(list)
    for page in pages:
        batches[(page["response_url"], page["response_sha256"])].append(page)
    edge_header = ["source_page_id", "target_title", "target_page_id", "occurrences"]
    page_keys = ["page_id", "title", "revision", "revision_timestamp", "fetched_at", "seed", "depth",
                 "discovered_from", "discovered_title", "has_html", "wikitext_sha256", "response_sha256"]
    totals = Counter()
    indegree = Counter()
    similarities = []
    with (out / "pages.csv").open("x", encoding="utf-8", newline="") as index, \
            compressed_text(out / "articles.jsonl.gz") as articles, \
            compressed_text(out / "links.csv.gz") as edges, \
            compressed_text(out / "html_articles.jsonl.gz") as html_articles, \
            compressed_text(out / "html_links.csv.gz") as html_edges:
        pw, ew, hw = csv.writer(index), csv.writer(edges), csv.writer(html_edges)
        pw.writerow(page_keys + ["revision_url", "outgoing_titles", "in_corpus_targets"])
        ew.writerow(edge_header)
        hw.writerow(edge_header)
        for (url, checksum), group in batches.items():
            response = json.loads(raw_body(raw / "api", url, checksum))
            revisions = {(p["pageid"], r["revid"]):r for p in response["query"]["pages"]
                         for r in p.get("revisions", [])}
            for page in group:
                pid, rev = page["page_id"], page["revision"]
                source = revisions[pid, rev]["slots"]["main"]["content"]
                if sha256(source.encode()).hexdigest() != page["wikitext_sha256"]:
                    raise ValueError(f"Changed article text: {pid}")
                attribution = dict(page_id=pid, title=page["title"], revision=rev,
                                   revision_url=f"https://vi.wikipedia.org/w/index.php?oldid={rev}")
                json_line(articles, {**attribution, "wikitext": source})
                links = source_links(source, prefixes)
                count, targets, occurrences = write_edges(ew, page, links, aliases, by_title)
                pw.writerow([page[k] for k in page_keys] + [attribution["revision_url"], count, len(targets)])
                totals.update(source_edges=count, source_occurrences=occurrences, internal_edges=len(targets),
                              sources_with_internal_edge=int(bool(targets)))
                indegree.update(targets)
                if pid in panel_by_id:
                    panel_row = panel_by_id[pid]
                    html = panel_html(raw, panel_row, namespaces)
                    if html["revision_id"] != rev:
                        raise ValueError(f"Unpaired revision: {pid}")
                    json_line(html_articles, {**attribution, "text":html["text"], "html_sha256":panel_row["html_sha256"],
                                              "html_fetched_at":panel_row["fetched_at"]})
                    visible = Counter(x["target_title"] for x in html["occurrences"]
                                      if not x["redlink"] and not x["excluded_context"])
                    hn, hi, ho = write_edges(hw, page, visible, aliases, by_title)
                    totals.update(html_edges=hn, html_internal_edges=len(hi), html_occurrences=ho)
                    h = {canonical(t, aliases) for t in visible} - {page["title"]}
                    w = {canonical(t, aliases) for t in links} - {page["title"]}
                    if w | h:
                        similarities.append(len(w & h) / len(w | h))
    capture_times = [r["fetched_at"] for r in pages + panel["pages"]]
    result = dict(edition="vi", source_pages=len(pages), html_pages=len(panel_by_id),
                  paired_html_revision_matches=len(panel_by_id), seed_pages=sum(r["depth"] == 0 for r in pages),
                  capture_start_utc=min(capture_times), capture_end_utc=max(capture_times),
                  skipped_panel_candidates=len(panel["skipped"]), skipped_expansion_candidates=len(manifest["skipped"]),
                  selected_by_seed=dict(Counter(r["seed"] for r in pages)), counts=dict(totals),
                  median_html_source_jaccard=median(similarities) if similarities else None,
                  nonempty_pairs_for_jaccard=len(similarities),
                  top_internal_indegree=[dict(title=by_id[pid]["title"], sources=n)
                                         for pid,n in indegree.most_common(10)],
                  mwparserfromhell=mw.__version__,
                  raw_manifests={name:file_digest(raw / name) for name in ("selection.json", "revisions.json")},
                  code_sha256={name:file_digest(Path(__file__).with_name(name))
                               for name in ("crawl.py", "vi_corpus.py", "vi_revisions.py", "vi_export.py")},
                  files={p.name:dict(bytes=p.stat().st_size, sha256=file_digest(p)) for p in sorted(out.iterdir())})
    write_json(out / "manifest.json", result)
    return result


def export(raw, output):
    if output.exists():
        raise FileExistsError(f"Choose a fresh output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as staging:
        ready = Path(staging) / "ready"
        ready.mkdir()
        result = build(raw, ready)
        ready.rename(output)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    summary = export(args.raw, args.output)
    print(json.dumps(summary["counts"], indent=2))
