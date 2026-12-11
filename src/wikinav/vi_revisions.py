"""Expand the Vietnamese HTML panel with batched, revision-backed API collection."""
import argparse
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
from urllib.parse import quote_plus

from .crawl import Client, parse_article
from .utils import file_digest, write_json


def raw_body(raw, url, expected):
    key = hashlib.sha256(url.encode()).hexdigest()
    path = raw / "raw" / f"{key}.body"
    if file_digest(path) != expected:
        raise ValueError(f"Changed raw capture: {url}")
    return path.read_bytes()


def panel_html(raw, row, namespaces):
    folder = raw / "seeds" if row["depth"] == 0 else raw
    body = raw_body(folder, row["url"], row["html_sha256"])
    html = parse_article(body.decode("utf-8"), row["url"], namespaces)
    if (html["page_id"], html["revision_id"]) != (row["page_id"], row["html_revision"]):
        raise ValueError(f"HTML identity changed: {row['title']}")
    return html


def frontier(raw, panel):
    pools = []
    namespaces = set(panel["namespaces"])
    known = {row["title"] for row in panel["pages"]}
    for row in panel["pages"]:
        html = panel_html(raw, row, namespaces)
        prefix = f"vi-frontier-v1:{row['page_id']}:"
        targets = sorted(html["body_targets"], key=lambda t: hashlib.sha256((prefix+t).encode()).digest())
        pools.append([(t, row["page_id"], row["seed"], row["depth"] + 1) for t in targets])
    for round_ in zip_longest(*pools):
        for item in round_:
            if item and item[0] not in known:
                known.add(item[0])
                yield item


def revision_batch(client, **selection):
    params = dict(prop="revisions", rvprop="ids|timestamp|content|contentmodel", rvslots="main", **selection)
    pages, aliases = {}, {}
    followed = set()
    while True:
        response, capture = client.api(**params)
        query = response["query"]
        for field in ("normalized", "redirects"):
            aliases.update((entry["from"], entry["to"]) for entry in query.get(field, []))
        for page in query.get("pages", []):
            if page.get("ns") != 0 or not page.get("revisions"):
                continue
            for rev in page["revisions"]:
                slot = rev.get("slots", {}).get("main", {})
                content = slot.get("content")
                if slot.get("contentmodel") != "wikitext" or not content or not content.strip():
                    continue
                pages[page["pageid"]] = dict(page_id=page["pageid"], title=page["title"], revision=rev["revid"],
                    revision_timestamp=rev["timestamp"], fetched_at=capture["fetched_at"], response_url=capture["url"],
                    response_sha256=capture["sha256"], wikitext_sha256=hashlib.sha256(content.encode()).hexdigest())
        more = response.get("continue")
        if not more:
            return pages, aliases
        marker = json.dumps(more, sort_keys=True)
        if marker in followed:
            raise ValueError("Repeated API continuation")
        followed.add(marker)
        params.update(more)


def canonical(title, aliases):
    seen = set()
    while title in aliases and title not in seen:
        seen.add(title)
        title = aliases[title]
    return title


def title_batches(pool):
    batch = []
    size = 0
    for item in pool:
        width = len(quote_plus(item[0])) + 3
        if batch and (len(batch) == 50 or size + width > 6000):
            yield batch
            batch, size = [], 0
        batch.append(item)
        size += width
    if batch:
        yield batch


def collect(raw, limit):
    path = raw / "revisions.json"
    panel_path = raw / "selection.json"
    panel = json.loads(panel_path.read_text())
    if limit < len(panel["pages"]):
        raise ValueError("Limit must include the whole HTML panel")
    if path.exists():
        saved = json.loads(path.read_text())
        if saved["requested_pages"] != limit or saved["panel_sha256"] != file_digest(panel_path):
            raise ValueError("Select a fresh raw output for a different corpus")
        return saved

    client = Client(raw / "api", "vi.wikipedia.org", delay=1, max_requests=2500, max_bytes=40_000_000)
    site, _ = client.api(meta="siteinfo", siprop="interwikimap")
    prefixes = sorted({item["prefix"].casefold() for item in site["query"]["interwikimap"]})
    records, skipped = {}, []
    aliases = dict(panel["aliases"])
    for offset in range(0, len(panel["pages"]), 50):
        group = panel["pages"][offset:offset+50]
        pages, _ = revision_batch(client, revids="|".join(str(r["html_revision"]) for r in group))
        for row in group:
            record = pages[row["page_id"]]
            if record["revision"] != row["html_revision"]:
                raise ValueError(f"Expected HTML revision for {row['title']}")
            records[row["page_id"]] = {**record, "depth": row["depth"], "seed": row["seed"],
                "discovered_title": row["discovered_title"], "has_html": True,
                "discovered_from": row["seed"] if row["depth"] else None}
    print(f"Verified {len(records)} HTML revisions. Discovering additional articles.", flush=True)
    batches = title_batches(frontier(raw, panel))
    next_update = ((len(records) // 500) + 1) * 500
    while len(records) < limit and (group := next(batches, None)):
        pages, changes = revision_batch(client, titles="|".join(x[0] for x in group), redirects="1")
        aliases.update(changes)
        by_title = {r["title"]:r for r in pages.values()}
        for title, parent, seed, depth in group:
            name = canonical(title, changes)
            record = by_title.get(name)
            if not record:
                skipped.append([title, "unavailable main-namespace wikitext"])
                continue
            if record["page_id"] in records:
                skipped.append([title, "duplicate page ID"])
                continue
            records[record["page_id"]] = {**record, "depth": depth, "seed": seed,
                "discovered_title": title, "has_html": False, "discovered_from": records[parent]["title"]}
            if len(records) == limit:
                break
        if len(records) >= next_update:
            print(f"Collected {len(records)} / {limit} revisions", flush=True)
            next_update += 500
    if len(records) != limit:
        raise RuntimeError(f"Frontier exhausted at {len(records)} / {limit} articles")
    manifest = dict(requested_pages=limit, panel_sha256=file_digest(panel_path), pages=list(records.values()),
                    aliases=aliases, interwiki_prefixes=prefixes, skipped=skipped)
    write_json(path, manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--pages", type=int, default=10_000)
    args = parser.parse_args()
    collect(args.raw, args.pages)
