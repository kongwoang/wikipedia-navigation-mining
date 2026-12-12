"""Train-only panel selection. Reconstruct in memory to verify a committed design."""
import argparse
import bisect
import csv
import hashlib
import io
import json
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from wikinav.utils import file_digest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'configs/vi-full-v1.toml'
DESIGN = ROOT / 'docs/VIWIKI_FULL_PROTOCOL.md'
REPORT = ROOT / 'reports/viwiki-2026'
PANEL = REPORT / 'research/frozen-v1'
PRIOR = REPORT / 'expansion/frozen/sources.json'
FULL = ROOT / 'data/processed/viwiki-full-20260501'
CORE = ROOT / 'data/processed/viwiki-benchmark-2026/historical_cohort.csv'
MONTHLY = ROOT / 'data/processed/viwiki-100000/train_monthly.parquet'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def order(salt, page_id):
    return hashlib.sha256(f'{salt}:{page_id}'.encode()).digest(), page_id


def validate(c):
    p, r, crawl = c['panels'], c['ranking'], c['crawl']
    times = [*c['train'], c['validation'], c['primary'], c['replication'], *c['horizons']]
    require(times == sorted(set(times)) and c['snapshot'][:7] <= c['train'][-1], 'Time order')
    require(p['exclude_core'] and p['lower'][0] == 0 and p['lower'] == sorted(set(p['lower'])), 'Strata')
    require(len(p['names']) == len(set(p['names'])) == len(p['lower']) == len(p['dev']) ==
            len(p['evaluation']) and min(*p['dev'], *p['evaluation']) > 0, 'Panel sizes')
    require(crawl['budgets'] == sorted(set(crawl['budgets'])) and
            crawl['starts'] <= min(crawl['budgets']) and max(crawl['budgets']) < crawl['reference']
            and crawl['primary_budget'] in crawl['budgets'] and crawl['primary_policy'] in crawl['policies']
            and len(set(crawl['seeds'])) == len(crawl['seeds']), 'Crawl plan')
    require(max(*r['recall_at'], r['main_k']) <= r['cutoff'], 'Cutoff')


def partition(rows, p):
    groups = [[] for _ in p['lower']]
    seen = set()
    for pid, degree, count in rows:
        require(pid not in seen and count >= 0 and p['degree'][0] <= degree <= p['degree'][1],
                'Invalid or duplicate eligible source')
        seen.add(pid)
        groups[bisect.bisect_right(p['lower'], count)-1].append((pid, degree, count))
    selected, stats = [], []
    for i, group in enumerate(groups):
        n, dev, evaluation = len(group), p['dev'][i], p['evaluation'][i]
        require(dev + evaluation <= n, 'Cannot fill panel without replacement')
        ordered = sorted(group, key=lambda row: order(p['salt'], row[0]))
        stats.append(dict(stratum=p['names'][i], population=n, dev=dev, evaluation=evaluation))
        for k, (pid, degree, count) in enumerate(ordered[:dev+evaluation]):
            split, size = ('dev', dev) if k < dev else ('evaluation', evaluation)
            selected.append((split, p['names'][i], pid, degree, count, n, size))
    return selected, stats


def csv_data(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode()


def build():
    c = tomllib.loads(CONFIG.read_text())
    validate(c)
    p, crawl = c['panels'], c['crawl']
    previous = json.loads(PRIOR.read_text())
    old = set(map(int, previous['excluded']))
    for members in previous['panels'].values():
        old.update(map(int, members))
    with CORE.open() as stream:
        core = {int(row['id']) for row in csv.DictReader(stream)}
    require(len(core) == 9947 and len(old) == 800 and old <= core, 'Prior panels changed')
    paths = [FULL/'sources.parquet', FULL/'links.parquet', FULL/'pages.parquet', CORE, MONTHLY]
    hashes = {str(f.relative_to(ROOT)):file_digest(f) for f in paths}
    expected = json.loads((REPORT/'research/summary.json').read_text())['inputs']
    require(all(expected[name] == value for name, value in hashes.items()), 'EDA input changed')
    for f in [PRIOR, CONFIG, DESIGN, Path(__file__).resolve(), ROOT/'src/wikinav/ranking.py',
              ROOT/'src/wikinav/evaluation.py', ROOT/'src/wikinav/sparse_models.py']:
        hashes[str(f.relative_to(ROOT))] = file_digest(f)
    starts = []
    with duckdb.connect() as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='2GB'")
        db.execute("CREATE TEMP TABLE profiles AS SELECT * FROM read_parquet(?)",[str(FULL/'sources.parquet')])
        db.execute("CREATE TEMP TABLE months AS SELECT * FROM read_parquet(?)",[str(MONTHLY)])
        require([v[0] for v in db.sql("SELECT DISTINCT month FROM months ORDER BY month").fetchall()]
                == c['train'], 'Unexpected input months')
        require(db.sql("""SELECT count(*) FROM profiles FULL JOIN
                (SELECT s,sum(n) AS clicks FROM months GROUP BY s) ON page_id=s
                WHERE page_id IS NULL OR train_clicks IS DISTINCT FROM coalesce(clicks,0)""").fetchone()[0]==0,
                'Source traffic mismatch')
        require(db.sql("SELECT count(*),count(distinct page_id) FROM profiles").fetchone()
                == (crawl['reference'],)*2, 'Incorrect catalog')
        eligible = db.execute("""SELECT page_id,out_degree,train_clicks FROM profiles
            ANTI JOIN read_csv_auto(?) ON page_id=id WHERE out_degree BETWEEN ? AND ?""",
            [str(CORE),*p['degree']]).fetchall()
        panels, strata = partition(eligible, p)
        # Catalog-based starts are common to all policies and blind to evaluation IDs and traffic.
        for seed in crawl['seeds']:
            roots = db.execute("""SELECT page_id FROM profiles
                ORDER BY sha256(? || page_id::VARCHAR),page_id LIMIT ?""",
                [f"{c['version']}:start:{seed}:",crawl['starts']]).fetchall()
            starts.extend((seed, i, row[0]) for i,row in enumerate(roots,1))
    require(not core.intersection(row[2] for row in panels), 'Legacy sources reintroduced')
    files = {
        'sources.csv':csv_data(['split','stratum','page_id','out_degree','train_clicks','population','sample_size'],panels),
        'starts.csv':csv_data(['seed','ordinal','page_id'],starts)
    }
    plan = dict(version=c['version'], inputs=hashes, prior_excluded=len(old), core_excluded=len(core),
                eligible=len(eligible), strata=strata, train_months=c['train'],
                scheduled_crawl_runs=len(crawl['policies'])*len(crawl['seeds']),
                checkpoints=len(crawl['policies'])*len(crawl['seeds'])*len(crawl['budgets']),
                outputs={name:hashlib.sha256(data).hexdigest() for name,data in files.items()})
    files['manifest.json'] = (json.dumps(plan,indent=2,sort_keys=True)+'\n').encode()
    return files,plan


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['freeze','verify'])
    args = cli.parse_args()
    files, plan = build()
    if args.command == 'freeze':
        if PANEL.exists():
            raise FileExistsError('Design exists. Verify it or use a new design version.')
        with TemporaryDirectory(dir=PANEL.parent) as tmp:
            stage = Path(tmp) / 'panel'
            stage.mkdir()
            for name, data in files.items():
                (stage/name).write_bytes(data)
            stage.rename(PANEL)
    for name, data in files.items():
        require((PANEL/name).read_bytes()==data, f'Frozen design differs: {name}')
    print(args.command, plan['eligible'], plan['strata'], plan['outputs'])


if __name__=='__main__':
    main()
