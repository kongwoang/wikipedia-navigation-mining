"""Reproducible offline traversal. Only expose a row on its first fetch."""
import csv
import heapq
import json
import resource
import sys
import time
import tomllib
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

from .utils import file_digest

ROOT = Path(__file__).resolve().parents[2]
CFG = tomllib.loads((ROOT/'configs/vi-full-v1.toml').read_text())
PLAN = CFG['crawl']
WORK = ROOT/'results/vi-full-v1'
GRAPH = ROOT/'data/processed/viwiki-full-20260501'
TRAIN = ROOT/'data/processed/viwiki-100000/train_monthly.parquet'
PANEL = ROOT/'reports/viwiki-2026/research/frozen-v1'
REPORT = ROOT/'reports/viwiki-2026/full-v1'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_design():
    m = json.loads((PANEL/'manifest.json').read_text())
    for directory, group in [(ROOT,'inputs'),(PANEL,'outputs')]:
        for name, value in m[group].items():
            check(file_digest(directory/name)==value, f'Changed input {name}')


def table(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def clock():
    return time.monotonic(), time.process_time()


def elapsed(start):
    wall, cpu = clock()
    return dict(wall_s=wall-start[0], cpu_s=cpu-start[1],
                peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=='darwin' else 1024))


def traverse(policy, seed, catalog, ptr, edges, popularity, roots, budgets):
    """Indices in catalog are dense node IDs. Queue order is independent of panel/labels."""
    start = clock()
    n = len(catalog)
    check(0 < roots <= min(budgets) and max(budgets)<=n and policy in PLAN['policies'],'Policy or budget')
    rng = np.random.Generator(np.random.PCG64(seed))
    visited = bytearray(n)
    discovered = bytearray(n)
    priority = policy in ('observed_inlinks','train_popularity')
    observed = policy == 'observed_inlinks'
    fifo = policy == 'bfs'
    pending = deque() if fifo else []
    if priority:
        rank = [0]*n
        for i,v in enumerate(catalog):
            rank[v] = i
        weights = [0]*n if observed else popularity
    order = []
    cost = []
    restarts = cursor = 0
    for k in range(1,max(budgets)+1):
        u = None
        if k<=roots:
            u = catalog[k-1]
        elif priority:
            while pending:
                v = catalog[heapq.heappop(pending) % n]
                if not visited[v]:
                    u = v
                    break
        elif pending:
            if fifo:
                u = pending.popleft()
            else:
                i = int(rng.integers(len(pending)))
                u = pending[i]
                pending[i] = pending[-1]
                pending.pop()
        if u is None:
            while visited[catalog[cursor]]:
                cursor += 1
            u = catalog[cursor]
            restarts += 1
        check(not visited[u], 'Repeated page fetch')
        visited[u] = 1
        order.append(u)
        for v in edges[ptr[u]:ptr[u+1]]:
            if visited[v] or (discovered[v] and not observed):
                continue
            discovered[v] = 1
            if priority:
                # Scores never decrease. Superseded entries cannot win before their replacement.
                if observed:
                    weights[v] += 1
                heapq.heappush(pending,rank[v]-n*weights[v])
            else:
                pending.append(v)
        if k == roots:
            # Initial pages first, even when one was discovered by an earlier start.
            if fifo:
                pending = deque(v for v in pending if not visited[v])
            elif not priority:
                pending = [v for v in pending if not visited[v]]
        if k in budgets:
            cost.append(dict(policy=policy, seed=seed,budget=k,restarts=restarts,**elapsed(start)))
    return np.asarray(order,dtype=np.int32),cost


def setup():
    verify_design()
    start = clock()
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    with duckdb.connect() as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='2GB'")
        ids, sizes, pop = db.sql(f"""SELECT page_id,text_bytes,coalesce(b,0)::BIGINT
            FROM '{GRAPH}/pages.parquet' LEFT JOIN
            (SELECT t,sum(n) b FROM '{TRAIN}' GROUP BY t) ON page_id=t ORDER BY page_id""").fetchnumpy().values()
        s,t = db.sql(f"SELECT s,t FROM '{GRAPH}/links.parquet' ORDER BY s,first_title_rank,t").fetchnumpy().values()
        ptr = np.r_[0,np.cumsum(np.bincount(np.searchsorted(ids,s),minlength=len(ids)))]
        edges = np.searchsorted(ids,t).astype(np.int32)
        check(np.array_equal(ids[edges],t) and ptr[-1]==len(t),'CSR mismatch')
        for key,data in dict(ids=ids,sizes=sizes,pop=pop,ptr=ptr,edges=edges).items():
            np.save(WORK/f'{key}.npy',data)
        pilot = []
        catalog_cost=[]
        expected = list(csv.DictReader((PANEL/'starts.csv').open()))
        for seed in PLAN['seeds']:
            timer = clock()
            ordered = db.execute("""SELECT page_id FROM read_parquet(?)
                ORDER BY sha256(? || page_id::VARCHAR),page_id""",
                [str(GRAPH/'pages.parquet'),f"{CFG['version']}:start:{seed}:"]).fetchnumpy()['page_id']
            check(ordered[:PLAN['starts']].tolist()==[int(r['page_id']) for r in expected if int(r['seed'])==seed],
                  'Initial seeds differ')
            catalog=np.searchsorted(ids,ordered).astype(np.int32)
            np.save(WORK/f'catalog-{seed}.npy',catalog)
            catalog_cost.append(dict(seed=seed,**elapsed(timer)))
            if seed == PLAN['seeds'][0]:
                for policy in PLAN['policies']:
                    order,log=traverse(policy,seed,catalog.tolist(),ptr.tolist(),memoryview(edges),
                                       pop.tolist(),PLAN['starts'],[1000])
                    np.save(WORK/f'pilot-{policy}.npy',order)
                    pilot.extend(log)
                print("Pilot",pilot,flush=True)
        table(REPORT/'pilot.csv',pilot)
        table(REPORT/'catalog_cost.csv',catalog_cost)
    table(REPORT/'setup.csv',[dict(**elapsed(start),graph_bytes=sum(f.stat().st_size for f in GRAPH.glob('*.parquet')),
        source_text_bytes=int(sizes.sum()),csr_bytes=ptr.nbytes+edges.nbytes,
        catalog_bytes=catalog.nbytes*len(PLAN['seeds']),lookup_bytes=ids.nbytes+sizes.nbytes+pop.nbytes)])


def simulate(seed):
    ptr, edges, pop, sizes, catalog = [np.load(WORK/f'{name}.npy',mmap_mode='r') for name in
                                      ['ptr','edges','pop','sizes',f'catalog-{seed}']]
    catalog,ptr,pop = catalog.tolist(),ptr.tolist(),pop.tolist()
    rows = []
    for policy in PLAN['policies']:
        order, cost=traverse(policy,seed,catalog,ptr,memoryview(edges),pop,PLAN['starts'],PLAN['budgets'])
        check(len(np.unique(order))==len(order),'Duplicate pages')
        if seed==PLAN['seeds'][0]:
            check(np.array_equal(order[:1000],np.load(WORK/f'pilot-{policy}.npy')),'Pilot mismatch')
        np.save(WORK/f'order-{policy}-{seed}.npy',order)
        volume=np.cumsum(sizes[order])
        for record in cost:
            record['bytes_read']=int(volume[record['budget']-1])
        rows.extend(cost)
        print(seed,policy,round(cost[-1]['wall_s'],2),flush=True)
    return rows


def main():
    check(not (WORK/'freeze.json').exists(),'Predictions are sealed')
    timer=clock()
    setup()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=[row for group in pool.map(simulate,PLAN['seeds']) for row in group]
    table(REPORT/'traversal.csv',rows)
    (REPORT/'crawl_time.json').write_text(json.dumps(elapsed(timer),indent=2)+'\n')


if __name__=='__main__':
    main()
