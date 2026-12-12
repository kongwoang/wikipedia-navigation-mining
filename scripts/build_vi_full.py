"""Index the May viwiki multistream archive and resolve static article links."""
import argparse
import bz2
import csv
import gzip
import json
import mmap
import re
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from wikinav.utils import file_digest
from wikinav.vi_expansion_data import ordered_links
from wikinav.vi_study import ARCHIVE, RAW, CATALOG, PREPARED, verify_file

DUMP = RAW / ARCHIVE
OUT = Path("data/processed/viwiki-full-20260501")
WORK = OUT / "work"
PREVIOUS = OUT.parent / "viwiki-100000"
SPEC = json.loads(CATALOG.read_text())[ARCHIVE]


def blocks():
    """The pinned dump has separate header and footer streams, 100 pages per body stream."""
    with DUMP.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        offsets = [m.start() for m in re.finditer(rb"BZh[1-9]1AY&SY", data)]
        if (not bz2.decompress(data[:offsets[1]]).rstrip().endswith(b"</siteinfo>") or
                bz2.decompress(data[offsets[-1]:]).strip() != b"</mediawiki>"):
            raise ValueError("Unexpected multistream boundaries")
    return list(zip(offsets[1:-1], offsets[2:]))


def read_block(stream, start, stop):
    stream.seek(start)
    body = bz2.decompress(stream.read(stop - start))
    root = ET.fromstring(b"<root>" + body + b"</root>")
    if not 1 <= len(root) <= 100:
        raise ValueError(f"Invalid block at {start}")
    return root


def extract(chunk, spans):
    dest = WORK / f"{chunk:04d}"
    if dest.is_dir():
        return int((dest / "count").read_text())
    count = 0
    with TemporaryDirectory(dir=WORK) as tmp:
        stage = Path(tmp)
        with DUMP.open("rb") as stream, gzip.open(stage / "pages.gz", "wt", newline="", compresslevel=1) as p, \
                gzip.open(stage / "titles.gz", "wt", newline="", compresslevel=1) as e:
            pages, titles = csv.writer(p), csv.writer(e)
            for start, stop in spans:
                for page in read_block(stream, start, stop):
                    if page.findtext("ns") != "0" or page.find("redirect") is not None:
                        continue
                    pid = int(page.findtext("id"))
                    rev = page.find("revision")
                    stamp = rev.findtext("timestamp")
                    if not stamp or stamp[:10] > "2026-05-01":
                        raise ValueError(f"Invalid revision date for {pid}")
                    text = rev.findtext("text") or ""
                    model = rev.findtext("model")
                    links = Counter(ordered_links(text)) if text and model == "wikitext" else {}
                    pages.writerow([pid, page.findtext("title"), int(rev.findtext("id")), stamp,
                                    model, len(text.encode()), start, stop, len(links)])
                    titles.writerows((pid, name, n, i) for i, (name, n) in enumerate(links.items(), 1))
                    count += 1
        (stage / "count").write_text(str(count))
        stage.rename(dest)
    return count


def collect(workers):
    verify_file(DUMP, SPEC)
    spans = blocks()
    WORK.mkdir(parents=True, exist_ok=True)
    total = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(extract, i // 64, spans[i:i+64]) for i in range(0, len(spans), 64)]
        for i, future in enumerate(as_completed(jobs), 1):
            total += future.result()
            if i % 10 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} batches, {total:,} pages", flush=True)
    return total


PAGE_SCHEMA = """{'page_id':'BIGINT','title':'VARCHAR','revision_id':'BIGINT',
    'revision_time':'TIMESTAMPTZ','model':'VARCHAR','text_bytes':'BIGINT',
    'block_start':'BIGINT','block_end':'BIGINT','unique_titles':'BIGINT'}"""
LINK_SCHEMA = "{'s':'BIGINT','target':'VARCHAR','n':'BIGINT','ord':'BIGINT'}"
CSV_OPTIONS = """compression='gzip', header=false, delim=',', quote='"', escape='"', parallel=false"""
FILES = ("pages.parquet", "links.parquet", "sources.parquet", "redirects.parquet")


def save_query(db, sql, path):
    db.execute(f"COPY ({sql}) TO '{path}' (FORMAT parquet, COMPRESSION zstd)")


def resolve(db, batches, stage):
    # Each source is confined to a single batch, so redirects can be merged locally.
    parts = stage / "parts"
    parts.mkdir()
    for i in range(0, len(batches), 20):
        paths = [str(batch / "titles.gz") for batch in batches[i:i+20]
                 if int((batch / "count").read_text())]
        if not paths:
            continue
        save_query(db, f"""
            SELECT s, canonical AS t, sum(n)::BIGINT occurrences, min(ord) first_title_rank
            FROM read_csv({paths!r}, columns={LINK_SCHEMA}, {CSV_OPTIONS}) l
            JOIN titlemap m ON m.title=l.target
            WHERE s != canonical
            GROUP BY s, canonical ORDER BY s, canonical
        """, parts / f"{i:04d}.parquet")
    save_query(db, f"SELECT * FROM '{parts}/*.parquet'", stage / "links.parquet")


def materialize(db, stage, batches):
    save_query(db, f"""
        SELECT * FROM read_csv('{WORK}/[0-9][0-9][0-9][0-9]/pages.gz',
            columns={PAGE_SCHEMA}, {CSV_OPTIONS}) ORDER BY page_id
    """, stage / "pages.parquet")
    save_query(db, """
        SELECT i.id AS redirect_id, i.title, i.redirect AS target_title, p.canonical AS target_id
        FROM inventory i JOIN pages p USING(id)
        WHERE i.redirect IS NOT NULL ORDER BY i.id
    """, stage / "redirects.parquet")
    print("Resolving static links and redirects", flush=True)
    resolve(db, batches, stage)
    db.execute(f"CREATE TEMP VIEW articles AS SELECT * FROM '{stage}/pages.parquet'")
    db.execute(f"CREATE TEMP VIEW graph AS SELECT * FROM '{stage}/links.parquet'")
    print("Calculating in-degree, out-degree and training counts", flush=True)
    save_query(db, """
        WITH outgoing AS (SELECT s, count(*) AS out_degree FROM graph GROUP BY s),
        incoming AS (SELECT t, count(*) AS in_degree FROM graph GROUP BY t),
        history AS (
            SELECT x.s, count(*) AS train_pairs, sum(n)::BIGINT AS train_clicks,
                   coalesce(sum(n) FILTER (WHERE g.t IS NOT NULL), 0)::BIGINT AS linked_clicks
            FROM train x LEFT JOIN graph g ON x.s=g.s AND x.t=g.t GROUP BY x.s
        )
        SELECT a.page_id, coalesce(o.out_degree,0) AS out_degree,
               coalesce(i.in_degree,0) AS in_degree, coalesce(h.train_pairs,0) AS train_pairs,
               coalesce(h.train_clicks,0) AS train_clicks, coalesce(h.linked_clicks,0) AS linked_clicks
        FROM articles a LEFT JOIN outgoing o ON o.s=a.page_id
        LEFT JOIN incoming i ON i.t=a.page_id LEFT JOIN history h ON h.s=a.page_id
        ORDER BY a.page_id
    """, stage / "sources.parquet")
    db.execute(f"CREATE TEMP VIEW profiles AS SELECT * FROM '{stage}/sources.parquet'")


def summary(db, sql):
    result = db.execute(sql)
    return dict(zip([col[0] for col in result.description], result.fetchone()))


def audit(db, stage):
    stats = summary(db, """
        SELECT count(*) AS articles, count(distinct page_id) AS unique_ids,
            count(distinct revision_id) AS revisions, countif(text_bytes>0) AS nonempty,
            countif(model='wikitext' AND text_bytes>0) AS parsed,
            sum(text_bytes) AS text_bytes, sum(unique_titles) AS raw_title_pairs
        FROM articles
    """)
    stats.update(summary(db, f"""
        SELECT count(*) AS redirects, countif(target_id IS NULL) AS unresolved_redirects
        FROM '{stage}/redirects.parquet'
    """))
    stats.update(summary(db, """
        SELECT count(*) AS edges, sum(occurrences) AS occurrences,
               countif(s=t OR occurrences<1 OR first_title_rank<1) AS invalid_edges FROM graph
    """))
    stats.update(summary(db, """
        SELECT count(*) AS profiles, countif(out_degree>0) AS outgoing_sources,
            countif(in_degree>0) AS destinations, countif(out_degree=0 AND in_degree=0) AS isolated,
            sum(in_degree) AS sum_in, sum(out_degree) AS sum_out,
            countif(train_clicks>0) AS train_sources, sum(train_clicks) AS train_clicks,
            sum(train_pairs) AS train_pairs, sum(linked_clicks) AS linked_clicks
        FROM profiles
    """))
    print("Checking all IDs, revisions and the full outgoing graph of the 100K sample", flush=True)
    db.execute(f"CREATE TEMP TABLE old AS SELECT page_id,revision_id FROM read_csv_auto('{PREVIOUS}/pages.csv')")
    checks = {
        "inventory_changes": """SELECT count(*) FROM articles a FULL JOIN
            (SELECT id FROM inventory WHERE redirect IS NULL) i ON i.id=a.page_id
            WHERE a.page_id IS NULL OR i.id IS NULL""",
        "previous_revision_changes": """SELECT count(*) FROM old ANTI JOIN articles USING(page_id,revision_id)""",
        "previous_edge_changes": f"""WITH current_edges AS (
            SELECT s,t,occurrences,first_title_rank FROM graph SEMI JOIN old ON s=page_id
        ) SELECT count(*) FROM current_edges x FULL JOIN '{PREVIOUS}/links.parquet' y USING(s,t)
            WHERE x.occurrences IS DISTINCT FROM y.occurrences
               OR x.first_title_rank IS DISTINCT FROM y.first_title_rank""",
        "orphan_train_ids": """SELECT count(*) FROM (SELECT s id FROM train UNION SELECT t FROM train)
            ANTI JOIN articles ON id=page_id"""
    }
    for key, sql in checks.items():
        stats[key] = db.execute(sql).fetchone()[0]
    if (any(stats[key] for key in checks) or stats["invalid_edges"] or
            not stats["articles"] == stats["unique_ids"] == stats["revisions"] == stats["profiles"] or
            not stats["edges"] == stats["sum_in"] == stats["sum_out"]):
        raise ValueError(stats)
    return stats


def article(db, stream, page_id):
    row = db.execute("""SELECT title,revision_id,block_start,block_end,text_bytes FROM articles
                        WHERE page_id=?""", [page_id]).fetchone()
    if row is None:
        raise KeyError(f"Article {page_id} is absent or is a redirect")
    title, rid, start, stop, size = row
    for page in read_block(stream, start, stop):
        if int(page.findtext("id")) == page_id:
            rev = page.find("revision")
            text = rev.findtext("text") or ""
            if (int(rev.findtext("id")) != rid or title != page.findtext("title")
                    or len(text.encode()) != size):
                raise ValueError(f"Inconsistent article index for {page_id}")
            return dict(page_id=page_id, title=title, revision_id=rid, timestamp=rev.findtext("timestamp"),
                        revision_url=f"https://vi.wikipedia.org/wiki/Special:PermanentLink/{rid}",
                        wikitext=text)
    raise ValueError(f"Incorrect block for {page_id}")


def publish():
    batches = sorted(WORK.glob("[0-9][0-9][0-9][0-9]"))
    if len(batches) != (len(blocks()) + 63) // 64:
        raise ValueError("Missing archive batches")
    with TemporaryDirectory(dir=OUT) as tmp, duckdb.connect(str(PREPARED / "study.duckdb"), read_only=True) as db:
        stage = Path(tmp)
        db.execute("SET threads=4")
        db.execute("SET memory_limit='3GB'")
        db.execute(f"SET temp_directory='{stage}/spill'")
        db.execute("SET TimeZone='UTC'")
        materialize(db, stage, batches)
        stats = audit(db, stage)
        with DUMP.open("rb") as f:
            sample = db.execute("SELECT page_id FROM articles ORDER BY hash(page_id) LIMIT 100").fetchall()
            for pid, in sample:
                article(db, f, pid)
        stats["random_access_checks"] = len(sample)
        print(stats, flush=True)
        manifest = dict(snapshot="2026-05-01", archive=SPEC, stats=stats,
                        sha256={name:file_digest(stage / name) for name in FILES})
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        for name in (*FILES, "manifest.json"):
            (stage / name).replace(OUT / name)


def verify():
    manifest = json.loads((OUT / "manifest.json").read_text())
    verify_file(DUMP, SPEC)
    for name in FILES:
        if file_digest(OUT / name) != manifest["sha256"][name]:
            raise ValueError(f"Checksum mismatch for {name}")
    print("Verified archive and all four tables", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "verify", "article"])
    parser.add_argument("--id", type=int, help="Historical article ID for the article command")
    parser.add_argument("--workers", type=int, default=7)
    args = parser.parse_args()
    if args.command == "article":
        if args.id is None:
            parser.error("article requires --id")
        with duckdb.connect() as db, DUMP.open("rb") as f:
            db.execute(f"CREATE VIEW articles AS SELECT * FROM '{OUT}/pages.parquet'")
            print(json.dumps(article(db, f, args.id), ensure_ascii=False))
        return
    if args.command == "build" and not (OUT / "manifest.json").exists():
        collect(args.workers)
        publish()
        verify()
        # Release only the generated batch files once the final tables are verified.
        for batch in WORK.glob("[0-9][0-9][0-9][0-9]"):
            for name in ("pages.gz", "titles.gz", "count"):
                (batch / name).unlink()
            batch.rmdir()
        if not any(WORK.iterdir()):
            WORK.rmdir()
    else:
        verify()


if __name__ == "__main__":
    main()
