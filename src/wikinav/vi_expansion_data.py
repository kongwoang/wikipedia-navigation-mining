"""Reconstruct direct destination articles and link positions from the historical archive."""
import argparse
import bz2
import csv
from datetime import date
from html import unescape
from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import duckdb
import mwparserfromhell as mw
from mwparserfromhell.nodes import Heading, Tag, Wikilink

from .crawl import title_key
from .extension_data import source_panels
from .study_data import literal
from .utils import file_digest, write_json
from .vi_export import compressed_text, json_line, source_links
from .vi_robustness import read
from .vi_study import ARCHIVE, CATALOG, PREPARED, RAW, ROOT, verify_file

DATA = Path("data/processed/viwiki-expanded-2026")
PROTOCOL = ROOT / "docs/VIWIKI_EXPANSION_PROTOCOL.md"
SKIP_TAGS = {"ref","references","gallery","nowiki","code","pre","math","syntaxhighlight","source",
             "templatedata","timeline","score","graph","mapframe","maplink"}


def ordered_links(source):
    """Visit retained wikilinks in document order, including formatted text and heading titles."""
    pending = [iter(mw.parse(source).nodes)]
    while pending:
        node = next(pending[-1], None)
        if node is None:
            pending.pop()
        elif isinstance(node, Wikilink):
            name = title_key(unescape(str(node.title)).split("#",1)[0].strip().lstrip(":"))
            if name and not any(c in name for c in "{}[]<>|"):
                yield name[0].upper() + name[1:]
        elif isinstance(node, Heading):
            pending.append(iter(node.title.nodes))
        elif isinstance(node, Tag) and node.contents and str(node.tag).strip().lower() not in SKIP_TAGS:
            pending.append(iter(node.contents.nodes))


def source_sets(prepared):
    with duckdb.connect(str(prepared/"study.duckdb"), read_only=True) as con:
        original = [str(r[0]) for r in con.execute("SELECT s FROM queries ORDER BY s").fetchall()]
    prior = source_panels(prepared, original)
    excluded = {int(i) for panel in prior.values() for i in panel}
    with duckdb.connect(str(prepared/"study.duckdb"), read_only=True) as con:
        rows = con.execute("""SELECT s FROM (SELECT s,row_number() OVER (PARTITION BY stratum
            ORDER BY sha256(concat('2029:',s::VARCHAR)),s) k FROM query_pool
            WHERE s NOT IN (SELECT unnest(?))) WHERE k<=50 ORDER BY s""",[sorted(excluded)]).fetchall()
    fresh = [str(s) for s, in rows]
    if len(excluded)!=600 or len(fresh)!=200 or excluded.intersection(map(int,fresh)):
        raise ValueError("Unexpected panel overlap or sample size")
    return {"original":original,"new_sources":fresh}, sorted(excluded)


def read_selection(con, prepared, panels):
    links = prepared/"archive_links.csv"
    con.execute(f"""CREATE TEMP TABLE original_edges AS SELECT DISTINCT a.s,m.canonical t
        FROM read_csv({literal(links)},columns={{'s':'BIGINT','target_title':'VARCHAR'}},header=true,delim=',',quote='"',escape='"') a
        JOIN historical.titlemap m ON a.target_title=m.title WHERE a.s!=m.canonical""")
    outside = {}
    for name, panel in panels.items():
        rows = con.execute("""SELECT DISTINCT e.t FROM original_edges e ANTI JOIN historical.cohort c ON e.t=c.id
            WHERE e.s IN (SELECT unnest(?)) ORDER BY e.t""",[list(map(int,panel))]).fetchall()
        outside[name] = [r[0] for r in rows]
    return outside


def extract(archive, sources, destinations, out):
    ns = "{http://www.mediawiki.org/xml/export-0.11/}"
    wanted = sources | destinations
    seen, unavailable = set(), []
    with (out/"positions.csv").open("x",newline="") as p, compressed_text(out/"external_links.csv.gz") as e, \
            compressed_text(out/"historical_articles.jsonl.gz") as t, (out/"revisions.csv").open("x",newline="") as r, bz2.open(archive) as dump:
        positions, edges, revisions = csv.writer(p), csv.writer(e), csv.writer(r)
        positions.writerow(["s","target_title","ordinal"])
        edges.writerow(["s","target_title"])
        revisions.writerow(["id","title","revision","timestamp","role"])
        it = ET.iterparse(dump,events=("start","end"))
        _, root = next(it)
        if root.tag != ns+"mediawiki":
            raise ValueError("Unexpected archive schema")
        for event, page in it:
            if event!="end" or page.tag!=ns+"page":
                continue
            pid = int(page.findtext(ns+"id"))
            if pid in wanted:
                if page.findtext(ns+"ns")!="0" or page.find(ns+"redirect") is not None or pid in seen:
                    raise ValueError("Expected a unique historical canonical article")
                seen.add(pid)
                rev = page.find(ns+"revision")
                stamp = rev.findtext(ns+"timestamp")
                rid = int(rev.findtext(ns+"id"))
                if date.fromisoformat(stamp[:10]) > date(2026,5,1):
                    raise ValueError("Article revision after the snapshot")
                title = page.findtext(ns+"title")
                role = "source" if pid in sources else "destination"
                revisions.writerow([pid,title,rid,stamp,role])
                content = rev.findtext(ns+"text")
                if rev.findtext(ns+"model")=="wikitext" and content:
                    json_line(t,dict(page_id=pid,title=title,revision_id=rid,timestamp=stamp,role=role,
                                     revision_url=f"https://vi.wikipedia.org/wiki/Special:PermanentLink/{rid}",wikitext=content))
                    if role=="source":
                        positions.writerows((pid,name,ordinal) for ordinal,name in enumerate(ordered_links(content),1))
                    else:
                        edges.writerows((pid,name) for name in source_links(content,set()))
                else:
                    unavailable.append(pid)
            root.clear()
    if seen != wanted or sources.intersection(unavailable):
        raise ValueError("Historical source or destination missing")
    return sorted(unavailable)


def prepare(raw, prepared, out):
    if out.exists():
        raise FileExistsError(out)
    archive = raw/ARCHIVE
    verify_file(archive,read(CATALOG)[ARCHIVE])
    panels, excluded = source_sets(prepared)
    out.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=out.parent) as tmp, duckdb.connect() as con:
        work = Path(tmp)/"stage"
        work.mkdir()
        con.execute(f"ATTACH {literal(prepared/'study.duckdb')} AS historical (READ_ONLY)")
        outside = read_selection(con,prepared,panels)
        sources = {int(s) for group in panels.values() for s in group}
        extras = set().union(*outside.values())
        print("Historical destinations", {k:len(v) for k,v in outside.items()}, "union",len(extras),flush=True)
        missing = extract(archive,sources,extras,work)
        con.execute(f"""CREATE TEMP TABLE positions AS SELECT a.s,m.canonical t,min(a.ordinal) first_occurrence
            FROM read_csv({literal(work/'positions.csv')},header=true,delim=',',quote='"',escape='"') a JOIN historical.titlemap m ON a.target_title=m.title
            WHERE a.s!=m.canonical GROUP BY a.s,m.canonical""")
        diff = con.execute("""WITH ref AS (SELECT s,t FROM original_edges WHERE s IN (SELECT unnest(?)))
            SELECT (SELECT count(*) FROM (SELECT * FROM ref EXCEPT SELECT s,t FROM positions)) +
                   (SELECT count(*) FROM (SELECT s,t FROM positions EXCEPT SELECT * FROM ref))""",[sorted(sources)]).fetchone()[0]
        if diff:
            raise ValueError(f"Position extractor changed {diff} candidate pairs")
        con.execute(f"""COPY (SELECT p.s,p.t,row_number() OVER(PARTITION BY p.s ORDER BY p.first_occurrence,p.t) pos,
            c.id IS NOT NULL AS in_core FROM positions p LEFT JOIN historical.cohort c ON p.t=c.id ORDER BY p.s,p.t)
            TO {literal(work/'candidates.parquet')} (FORMAT PARQUET)""")
        con.execute("CREATE TEMP TABLE vertices AS SELECT id FROM historical.cohort UNION SELECT unnest(?)",[sorted(extras)])
        con.execute(f"""COPY (WITH all_edges AS (SELECT s,t FROM original_edges UNION ALL
            SELECT a.s,m.canonical t FROM read_csv({literal(work/'external_links.csv.gz')},header=true,delim=',',quote='"',escape='"',
            columns={{'s':'BIGINT','target_title':'VARCHAR'}}) a JOIN historical.titlemap m ON a.target_title=m.title
            WHERE a.s!=m.canonical) SELECT DISTINCT e.s,e.t FROM all_edges e JOIN vertices v ON e.t=v.id ORDER BY e.s,e.t)
            TO {literal(work/'edges.parquet')} (FORMAT PARQUET)""")
        write_json(work/"selection.json",dict(panels=panels,outside=outside,previous_source_ids=excluded))
        write_json(work/"manifest.json",dict(snapshot="2026-05-01",public_protocol_sha256=file_digest(PROTOCOL),
            preparation_sha256=file_digest(Path(__file__)),base_manifest_sha256=file_digest(prepared/"manifest.json"),
            base_archive_links_sha256=file_digest(prepared/"archive_links.csv"),archive_sha1=read(CATALOG)[ARCHIVE]["sha1"],
            sources=len(sources),added_by_panel={k:len(v) for k,v in outside.items()},unique_extra=len(extras),
            unavailable_wikitext=missing,artifacts={p.name:file_digest(p) for p in sorted(work.iterdir())}))
        work.rename(out)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared",type=Path,default=PREPARED)
    parser.add_argument("--raw",type=Path,default=RAW)
    parser.add_argument("--output",type=Path,default=DATA)
    args=parser.parse_args()
    prepare(args.raw,args.prepared,args.output)
