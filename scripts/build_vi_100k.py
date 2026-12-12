"""Build a nested, training-enriched May 2026 corpus from local Wikipedia data."""
import bz2
import csv
import gzip
import json
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb

from wikinav.vi_study import ARCHIVE, CATALOG, PREPARED, RAW, verify_file
from wikinav.vi_expansion_data import ordered_links
from wikinav.utils import file_digest

OUT = Path("data/processed/viwiki-100000")
OLD = Path("data/processed/viwiki-expanded-2026/revisions.csv")
SIZE = 100_000


def selection(con):
    rows = con.execute("""
        WITH prior AS (SELECT id FROM read_csv_auto(?)),
        endpoints AS (SELECT s id FROM train UNION SELECT t FROM train)
        SELECT i.id, CASE WHEN in_cohort THEN 'core'
            WHEN p.id IS NOT NULL THEN 'expansion'
            WHEN e.id IS NOT NULL THEN 'train'
            ELSE 'random' END AS origin
        FROM inventory i LEFT JOIN prior p USING(id) LEFT JOIN endpoints e USING(id)
        WHERE redirect IS NULL
        ORDER BY origin='random', sha256('vi100k-v1:' || i.id::VARCHAR), i.id
        LIMIT 101000
    """, [str(OLD)]).fetchall()
    if len(rows) <= SIZE or rows[SIZE][1] != 'random':
        raise ValueError('Required articles exceed budget or insufficient reserve')
    return dict(rows)


def extract(wanted):
    ns = '{http://www.mediawiki.org/xml/export-0.11/}'
    with bz2.open(RAW/ARCHIVE) as stream:
        events = ET.iterparse(stream, events=('start','end'))
        _, root = next(events)
        for event, page in events:
            if event != 'end' or page.tag != ns+'page':
                continue
            pid = int(page.findtext(ns+'id'))
            if pid in wanted:
                rev = page.find(ns+'revision')
                stamp = rev.findtext(ns+'timestamp')
                if (page.findtext(ns+'ns') != '0' or page.find(ns+'redirect') is not None
                        or stamp[:10] > '2026-05-01'):
                    raise ValueError(pid)
                text = rev.findtext(ns+'text')
                if text and rev.findtext(ns+'model') == 'wikitext':
                    rid = int(rev.findtext(ns+'id'))
                    yield dict(page_id=pid, title=page.findtext(ns+'title'), revision_id=rid,
                               timestamp=stamp, origin=wanted[pid], wikitext=text,
                               revision_url=f'https://vi.wikipedia.org/wiki/Special:PermanentLink/{rid}')
            root.clear()


def collect(con):
    wanted = selection(con)
    print(Counter(list(wanted.values())[:SIZE]), flush=True)
    cache = OUT/'cache'
    cache.mkdir(exist_ok=True)
    seen = set()
    for path in sorted(cache.glob('*.gz')):
        with gzip.open(path,'rt') as f:
            seen.update(json.loads(line)['page_id'] for line in f)
    if not (cache/'complete').exists():
        batch = []
        for row in extract(wanted):
            if row['page_id'] in seen:
                continue
            batch.append(row)
            seen.add(row['page_id'])
            if len(batch)==1000:
                save(cache,batch)
                batch = []
                if len(seen)%5000==0:
                    print('Extracted', len(seen), flush=True)
        if batch:
            save(cache,batch)
        (cache/'complete').touch()
    chosen = [pid for pid in wanted if pid in seen][:SIZE]
    if len(chosen)!=SIZE:
        raise ValueError(len(chosen))
    print('Skipped', sorted(wanted.keys()-seen), flush=True)
    (OUT/'selection.json').write_text(json.dumps({pid:wanted[pid] for pid in chosen}))



def save(cache,batch):
    temp = cache/'writing.tmp'
    with gzip.open(temp,'wt',compresslevel=1) as f:
        for row in batch:
            print(json.dumps(row,ensure_ascii=False),file=f)
    temp.replace(cache/f"{batch[0]['page_id']:010}.gz")


def parse(path):
    target = OUT/'parsed'/path.name
    if target.exists():
        return
    temp = target.with_suffix('.tmp')
    with gzip.open(path,'rt') as src, gzip.open(temp,'wt',compresslevel=1,newline='') as out:
        writer = csv.writer(out)
        for line in src:
            row = json.loads(line)
            links = Counter(ordered_links(row['wikitext']))
            writer.writerows((row['page_id'],title,n,i) for i,(title,n) in enumerate(links.items(),1))
    temp.replace(target)


def parse_all():
    (OUT/'parsed').mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=7) as pool:
        for i,_ in enumerate(pool.map(parse, sorted((OUT/'cache').glob('*.gz'))),1):
            if i%10==0:
                print('Parsed batches',i,flush=True)


def training_tables(con):
    """Keep every mapped training pair, including those absent from the snapshot."""
    con.execute(f"""COPY (SELECT month,s,t,n FROM train_monthly ORDER BY month,s,t)
        TO '{OUT}/train_monthly.parquet' (FORMAT parquet, compression zstd)""")
    con.execute(f"""COPY (
        WITH degree AS (
            SELECT s,count(*) resolved_out,countif(in_sample) internal_out
            FROM graph GROUP BY s
        ), history AS (
            SELECT x.s,count(*) train_pairs,sum(n)::BIGINT train_clicks,
                coalesce(sum(n) FILTER (WHERE g.t IS NOT NULL),0)::BIGINT linked_clicks
            FROM train x LEFT JOIN graph g ON x.s=g.s AND x.t=g.t GROUP BY x.s
        )
        SELECT page_id,origin,coalesce(resolved_out,0) resolved_out,
            coalesce(internal_out,0) internal_out,coalesce(train_pairs,0) train_pairs,
            coalesce(train_clicks,0) train_clicks,coalesce(linked_clicks,0) linked_clicks
        FROM sample LEFT JOIN degree ON page_id=degree.s
        LEFT JOIN history ON page_id=history.s ORDER BY page_id
    ) TO '{OUT}/sources.csv' (HEADER, DELIMITER ',')""")
    con.execute(f"CREATE TEMP VIEW profiles AS SELECT * FROM read_csv_auto('{OUT}/sources.csv')")
    mismatch = con.execute(f"""WITH monthly AS (
        SELECT s,t,sum(n) n FROM '{OUT}/train_monthly.parquet' GROUP BY s,t
    ) SELECT count(*) FROM monthly FULL JOIN train USING(s,t)
        WHERE monthly.n IS DISTINCT FROM train.n""").fetchone()[0]
    if mismatch:
        raise ValueError('Monthly counts differ from training pairs')
    row = con.execute("""SELECT countif(train_clicks>0),sum(train_pairs),sum(train_clicks),
        sum(linked_clicks),countif(internal_out=0) FROM profiles""").fetchone()
    return dict(zip(['train_sources','train_pairs','train_clicks','linked_clicks','zero_internal_out'],row))


def export(con):
    selected = json.loads((OUT/'selection.json').read_text())
    index = OUT/'pages.csv'
    with index.open('w',newline='') as f, gzip.open(OUT/'articles.jsonl.gz','wt',compresslevel=1) as text:
        writer = csv.writer(f)
        cols = ['page_id','title','revision_id','timestamp','origin','revision_url']
        writer.writerow(cols)
        for path in sorted((OUT/'cache').glob('*.gz')):
            with gzip.open(path,'rt') as src:
                for line in src:
                    row = json.loads(line)
                    if str(row['page_id']) in selected:
                        writer.writerow([row[k] for k in cols])
                        text.write(line)
    con.execute("SET threads=5")
    con.execute("SET memory_limit='4GB'")
    con.execute("CREATE TEMP TABLE sample AS SELECT * FROM read_csv_auto(?)",[str(index)])
    counts = con.execute("SELECT count(*), count(distinct page_id), count(distinct revision_id) FROM sample").fetchone()
    if counts != (SIZE,SIZE,SIZE):
        raise ValueError(counts)
    print('Writing graph',flush=True)
    con.execute(f"""COPY (
        SELECT s,canonical t,sum(n)::BIGINT occurrences,min(ord) first_title_rank,
               bool_or(d.page_id IS NOT NULL) in_sample
        FROM read_csv('{OUT}/parsed/*.gz',compression='gzip',header=false,delim=',',
            quote='"',escape='"',columns={{'s':'BIGINT','target':'VARCHAR','n':'BIGINT','ord':'BIGINT'}}) l
        JOIN sample a ON a.page_id=s JOIN titlemap m ON m.title=l.target
        LEFT JOIN sample d ON d.page_id=m.canonical
        WHERE s!=canonical GROUP BY s,canonical ORDER BY s,t
    ) TO '{OUT}/links.parquet' (FORMAT parquet, compression zstd)""")
    con.execute(f"CREATE TEMP VIEW graph AS SELECT * FROM '{OUT}/links.parquet'")
    stats = {}
    for name,sql in {
        'resolved_edges':'SELECT count(*) FROM graph',
        'internal_edges':'SELECT count(*) FROM graph WHERE in_sample',
        'internal_sources':'SELECT count(distinct s) FROM graph WHERE in_sample',
        'core_changes':"""WITH sub AS (SELECT s,t FROM graph JOIN cohort a ON a.id=s JOIN cohort b ON b.id=t)
            SELECT count(*) FROM h FULL JOIN sub USING(s,t) WHERE h.s IS NULL OR sub.s IS NULL""",
        'old_revision_changes':f"""SELECT count(*) FROM
            (SELECT id,revision FROM cohort UNION SELECT id,revision FROM read_csv_auto('{OLD}')) old
            ANTI JOIN sample ON page_id=id AND revision_id=revision""",
        'missing_train_endpoints':"""SELECT count(*) FROM (SELECT s id FROM train UNION SELECT t FROM train)
            ANTI JOIN sample ON page_id=id"""
    }.items():
        stats[name] = con.execute(sql).fetchone()[0]
    stats.update(training_tables(con))
    print(stats,flush=True)
    if any(stats[k] for k in ['core_changes','old_revision_changes','missing_train_endpoints']):
        raise ValueError(stats)
    manifest = dict(snapshot='2026-05-01',archive=json.loads(CATALOG.read_text())[ARCHIVE],
                    articles=SIZE,origins=Counter(selected.values()),stats=stats,
                    sha256={f:file_digest(OUT/f) for f in ['pages.csv','articles.jsonl.gz','links.parquet','selection.json','train_monthly.parquet','sources.csv']})
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    if (OUT/'manifest.json').exists():
        manifest = json.loads((OUT/'manifest.json').read_text())
        for name, checksum in manifest['sha256'].items():
            if file_digest(OUT/name) != checksum:
                raise ValueError(f'Checksum mismatch for {name}')
        print('Verified existing corpus', manifest['stats'])
        raise SystemExit(0)
    verify_file(RAW/ARCHIVE,json.loads(CATALOG.read_text())[ARCHIVE])
    with duckdb.connect(str(PREPARED/'study.duckdb'),read_only=True) as con:
        collect(con)
    parse_all()
    with duckdb.connect(str(PREPARED/"study.duckdb"),read_only=True) as con:
        export(con)
