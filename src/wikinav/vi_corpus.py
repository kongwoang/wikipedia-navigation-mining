"""Collect distinct Vietnamese Wikipedia articles from round-robin seed neighbourhoods."""
import argparse
import hashlib
from itertools import islice, zip_longest
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote

from .crawl import Client, parse_article, title_key
from .utils import file_digest, write_json


def neighbours(seeds):
    """Stable within-seed shuffles avoid exhausting a single large article first."""
    pools = []
    for seed in seeds:
        name = seed["api"]["title"]
        def order(title):
            return hashlib.sha256(f"vi-corpus-v1\0{name}\0{title}".encode()).digest()
        pool = sorted(seed["html"]["body_targets"], key=order)
        pools.append([(name, title) for title in pool])
    seen = {seed["api"]["title"] for seed in seeds}
    for row in zip_longest(*pools):
        for item in row:
            if item and item[1] not in seen:
                seen.add(item[1])
                yield item


def resolve(client, candidates):
    response, capture = client.api(prop="info", redirects="1", titles="|".join(title for _, title in candidates))
    query = response["query"]
    aliases = {row["from"]: row["to"] for field in ("normalized", "redirects") for row in query.get(field, [])}
    pages = {p["title"]: p for p in query["pages"] if p["ns"] == 0 and "lastrevid" in p}
    for source, title in candidates:
        canonical = title
        visited = set()
        while canonical in aliases and canonical not in visited:
            visited.add(canonical)
            canonical = aliases[canonical]
        yield source, title, pages.get(canonical), capture["sha256"]


def read_seeds(raw):
    state = json.loads((raw / "state.json").read_text())
    seeds = []
    for title in state["signature"]["config"]["seeds"]:
        entry = state["completed"][title]
        path = raw / entry["artifact"]
        if file_digest(path) != entry["sha256"]:
            raise ValueError(f"Changed seed record: {title}")
        seed = json.loads(path.read_text())
        if not seed["comparison"]["matched_revision"] or not seed["html"]["body_targets"]:
            raise ValueError(f"Seed requires revision/extraction review: {title}")
        seeds.append(seed)
    return seeds


def collect(raw, limit):
    seed_dir = raw / "seeds"
    seeds = read_seeds(seed_dir)
    if limit < len(seeds):
        raise ValueError("Corpus size must include all seeds")
    client = Client(raw, "vi.wikipedia.org", delay=1, max_requests=2500, max_bytes=12_000_000)
    client.robots()
    site, _ = client.api(meta="siteinfo", siprop="namespaces|namespacealiases")
    namespaces = {title_key(ns[k]).casefold() for ns in site["query"]["namespaces"].values()
                  for k in ("name", "canonical") if ns["id"] and ns.get(k)}
    namespaces.update(title_key(a["alias"]).casefold() for a in site["query"]["namespacealiases"] if a["id"])
    rows, skipped, aliases = [], [], {}
    seen_ids = set()

    def include(seed_title, title, pid, revision, html, capture, metadata_hash, depth):
        rows.append(dict(seed=seed_title, discovered_title=title, page_id=pid, depth=depth,
                         api_revision=revision, html_revision=html["revision_id"],
                         url=capture["url"], html_sha256=capture["sha256"], fetched_at=capture["fetched_at"],
                         metadata_sha256=metadata_hash, title=aliases[title]))
        seen_ids.add(pid)

    for seed in seeds:
        page, html = seed["api"], seed["html"]
        original = seed["seed_or_discovered_title"]
        aliases[original] = page["title"]
        include(page["title"], original, page["page_id"], page["revision_id"], html, html["request"],
                page["requests"][0]["sha256"], 0)

    # Use 25 titles per query to keep URL sizes bounded after UTF-8 escaping.
    candidates = neighbours(seeds)
    while len(rows) < limit and (group := list(islice(candidates, 25))):
        for source, title, page, metadata_hash in resolve(client, group):
            if not page:
                skipped.append([title, "missing or outside article namespace"])
                continue
            aliases[title] = page["title"]
            if page["pageid"] in seen_ids:
                skipped.append([title, "duplicate page ID"])
                continue
            url = "https://vi.wikipedia.org/wiki/" + quote(page["title"].replace(" ", "_"), safe="")
            try:
                body, capture = client.fetch(url, "html")
            except HTTPError as error:
                if error.code not in (301, 302, 404, 410):
                    raise
                skipped.append([title, f"HTTP {error.code}"])
                continue
            html = parse_article(body.decode("utf-8"), url, namespaces)
            if html["page_id"] != page["pageid"] or not html["revision_id"] or not html["body_roots"] or not html["text"]:
                skipped.append([title, "HTML identity or article body missing"])
                continue
            include(source, title, page["pageid"], page["lastrevid"], html, capture, metadata_hash, 1)
            if len(rows) % 25 == 0:
                print(f"Collected {len(rows)} / {limit}", flush=True)
            if len(rows) == limit:
                break
    if len(rows) != limit:
        raise RuntimeError(f"Exhausted candidate pool at {len(rows)} / {limit}")
    manifest = dict(edition="vi", requested_pages=limit, pages=rows, skipped=skipped, aliases=aliases,
                    namespaces=sorted(namespaces))
    path = raw / "selection.json"
    if path.exists():
        if json.loads(path.read_text()) != manifest:
            raise ValueError("New selection differs from the existing frozen collection")
    else:
        write_json(path, manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--pages", type=int, default=500)
    args = parser.parse_args()
    collect(args.raw, args.pages)
