"""Descriptive, train-only analysis of the entire May 2026 Vietnamese static graph."""
import csv
import json
import math
from pathlib import Path

import duckdb
import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from scipy.stats import rankdata

from wikinav.utils import file_digest

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "data/processed/viwiki-full-20260501"
SAMPLE = ROOT / "data/processed/viwiki-100000"
CORE = ROOT / "data/processed/viwiki-benchmark-2026"
OUT = ROOT / "reports/viwiki-2026/research"
MONTHS = ["2026-03", "2026-04", "2026-05"]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def table(name, rows):
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def array(db, query):
    return tuple(db.execute(query).fetchnumpy().values())


def positions(ids, keys):
    loc = np.searchsorted(ids, keys)
    check((loc < len(ids)).all() and np.array_equal(ids[loc], keys), "Unmapped node")
    return loc.astype('int32')


def pagerank(graph, alpha=0.85, tol=1e-11):
    degree = np.diff(graph.indptr)
    inverse = 1.0 / np.maximum(degree, 1)
    n = len(degree)
    rank = np.full(n, 1.0/n)
    transposed = graph.T.tocsr()
    dangling = degree == 0

    def step(r):
        return alpha * (transposed @ (r * inverse)) + (1 - alpha + alpha*r[dangling].sum()) / n

    for iteration in range(1, 501):
        updated = step(rank)
        if np.abs(updated - rank).sum() < tol:
            residual = np.abs(step(updated) - updated).sum()
            check(residual < tol and abs(updated.sum()-1) < 1e-10 and updated.min()>0, "Invalid PageRank")
            return updated, dict(alpha=alpha, iterations=iteration, residual_l1=float(residual),
                                 mass=float(updated.sum()), tolerance=tol)
        rank = updated
    raise RuntimeError("PageRank did not converge")


def components(graph):
    rows = []
    for mode in ('weak', 'strong'):
        count, labels = connected_components(graph, connection=mode, directed=True)
        sizes = np.bincount(labels)
        check(len(sizes) == count and sizes.sum() == graph.shape[0], "Invalid components")
        rows.append(dict(mode=mode, count=count, singleton=int((sizes==1).sum()),
                         largest=int(sizes.max()), fraction=float(sizes.max()/len(labels))))
    return rows


def overlap(a, b):
    """Previous and next month on one aligned support, including zero-count cells."""
    shared = (a>0) & (b>0)
    return dict(previous=int((a>0).sum()), following=int((b>0).sum()), shared=int(shared.sum()),
                jaccard=float(shared.sum()/((a+b)>0).sum()),
                weighted_jaccard=float(np.minimum(a,b).sum()/np.maximum(a,b).sum()),
                new_click_share=float(b[a==0].sum()/b.sum()), lost_click_share=float(a[b==0].sum()/a.sum()))


def drift(s, counts):
    monthly, changes = [], []
    sources = np.array([np.bincount(s, weights=v) for v in counts])
    for month, v, x in zip(MONTHS, counts, sources):
        monthly.append(dict(month=month, sources=(x>0).sum(), pairs=(v>0).sum(), clicks=v.sum(),
                            minimum=v[v>0].min(), at_10=(v==10).sum()))
    for i, j in ((0,1),(1,2),(0,2)):
        for unit, series in (("source", sources),("pair",counts)):
            changes.append(dict(start=MONTHS[i], end=MONTHS[j], unit=unit, **overlap(series[i],series[j])))
    table("monthly", monthly)
    table("drift", changes)


def quantiles(series):
    probs = [0, .25, .5, .75, .9, .95, .99, .999, 1]
    return [dict(measure=name, size=v.size, zeros=(v==0).sum(), mean=v.mean(),
                 **dict(zip(["min","p25","p50","p75","p90","p95","p99","p999","max"],
                            np.quantile(v,probs)))) for name,v in series.items()]


def relatedness(x, y):
    """Spearman rho with midranks and explicit ties."""
    return float(np.corrcoef(rankdata(x), rankdata(y))[0,1])


def history_check(s, monthly, out, live):
    """Use only March-April history for this descriptive May label availability check."""
    def mass(v):
        return np.bincount(s, weights=v, minlength=len(out)).astype(np.int64)
    earlier = mass(monthly[0] + monthly[1])
    may = mass(monthly[2])
    linked = mass(monthly[2]*live)
    rows = []
    for scope, eligible in [('all', out>=0), ('degree_5_500', (out>=5)&(out<=500))]:
        for name, mask in [('0',earlier==0), ('1-99',(earlier>0)&(earlier<100)),
                           ('100-999',(earlier>=100)&(earlier<1000)),('1000+',earlier>=1000)]:
            group = mask & eligible
            rows.append(dict(scope=scope,march_april=name, n=group.sum(),may_observed=(may[group]>0).sum(),
                             fraction=(may[group]>0).mean(), may_linked=(linked[group]>0).sum(),
                             may_traffic=may[group].sum()))
    table("availability",rows)


def examples(db, ids, ind, out, pr, incoming, traffic):
    rows = []
    for feature, vals in [('indegree',ind),('pagerank',pr),('incoming',incoming)]:
        for rank, i in enumerate(np.argsort(-vals,kind='stable')[:10], 1):
            rows.append(dict(feature=feature,rank=rank,id=int(ids[i]),indegree=ind[i],outdegree=out[i],
                             pagerank=pr[i],incoming=incoming[i],outgoing=traffic[i]))
    labels = db.execute(f"""SELECT page_id, title, revision_id FROM '{FULL}/pages.parquet'
                     WHERE page_id IN (SELECT unnest(?))""", [[r['id'] for r in rows]]).fetchall()
    mapping = {idx:(name,revision) for idx,name,revision in labels}
    for r in rows:
        r['title'],r['revision_id'] = mapping[r['id']]
    table("examples", rows)


def audit_inputs():
    hashes = {}
    for root, files in [(FULL, ["sources.parquet", "links.parquet", "pages.parquet"]),
                        (SAMPLE, ["pages.csv","train_monthly.parquet"])]:
        spec = json.loads((root/"manifest.json").read_text())
        for name in files:
            value = file_digest(root/name)
            check(value == spec["sha256"][name], f"Input changed: {name}")
            hashes[str((root/name).relative_to(ROOT))] = value
    for name in ["manifest.json","historical_cohort.csv"]:
        hashes[str((CORE/name).relative_to(ROOT))] = file_digest(CORE/name)
    return hashes


def run(db):
    OUT.mkdir(exist_ok=True, parents=True)
    inputs = audit_inputs()
    db.execute("SET memory_limit='2GB'")
    db.execute("SET threads=4")
    ids, ind, out, traffic, linked, pairs = array(db, f"""
        SELECT page_id,in_degree,out_degree,train_clicks,linked_clicks,train_pairs
        FROM '{FULL}/sources.parquet' ORDER BY page_id""")
    n = len(ids)
    check(np.all(np.diff(ids)>0), "Nonunique inventory")
    ss, tt = array(db, f"SELECT s,t FROM '{FULL}/links.parquet'")
    source, target = positions(ids,ss), positions(ids,tt)
    del ss,tt
    m = len(source)
    graph = sparse.csr_matrix((np.ones(m,dtype=np.int8),(source,target)),shape=(n,n))
    check(graph.nnz==m and not (source==target).any(), "Parallel edge or loop")
    check(np.array_equal(out,np.diff(graph.indptr)) and
          np.array_equal(ind,np.bincount(target,minlength=n)), "Degree mismatch")
    print("Components and reciprocity", flush=True)
    stats = dict(nodes=n, edges=m, density=m/(n*(n-1)), reciprocal=int(graph.multiply(graph.T).nnz),
                 isolated=int(((out+ind)==0).sum()), components=components(graph))
    print("Global PageRank", flush=True)
    pr, diagnostics = pagerank(graph)
    stats["pagerank"] = diagnostics
    meta = json.loads((CORE/"manifest.json").read_text())
    check(meta["protocol"]["train_months"] == MONTHS, "Unexpected time window")
    actual, = array(db, f"SELECT DISTINCT month FROM '{SAMPLE}/train_monthly.parquet' ORDER BY month")
    check(list(actual)==MONTHS, "Unexpected Clickstream months")
    columns = ','.join(f"sum(CASE WHEN month='{mth}' THEN n ELSE 0 END)::BIGINT" for mth in MONTHS)
    raw_s, raw_t, *monthly = array(db, f"""SELECT s,t,{columns}
        FROM '{SAMPLE}/train_monthly.parquet' GROUP BY s,t ORDER BY s,t""")
    s, t = positions(ids,raw_s), positions(ids,raw_t)
    counts = np.stack(monthly)
    events = counts.sum(0)
    live = graph[s,t].A1.astype(bool)
    def aggregate(keys, weights):
        return np.bincount(keys, weights=weights, minlength=n).astype(np.int64)
    incoming = aggregate(t, events)
    check(np.array_equal(aggregate(s, events),traffic) and np.array_equal(aggregate(s, events*live),linked)
          and np.array_equal(np.bincount(s,minlength=n),pairs), "Monthly reconciliation failed")
    for month, cells, audit in zip(MONTHS,counts,meta["training_audits"], strict=True):
        check(month in audit["file"] and cells.sum()==audit['ledger']['kept']['mass'], "Training audit mismatch")
    stats["raw_audits"] = meta["training_audits"]
    drift(s, counts)
    history_check(s,counts,out,live)
    examples(db,ids,ind,out,pr,incoming,traffic)
    active = traffic>0
    stats.update(dict(train_clicks=int(events.sum()),train_pairs=len(events),linked_pairs=int(live.sum()),
                      linked_clicks=int(events[live].sum()), active_sources=int(active.sum()),
                      with_links_no_history=int(((out>0)&~active).sum()),
                      with_links_no_linked_history=int(((out>0)&(linked==0)).sum()),
                      active_no_linked_history=int((active&(linked==0)).sum())))
    print("Coverage and population comparisons", flush=True)
    small, = array(db, f"SELECT id FROM read_csv_auto('{CORE}/historical_cohort.csv')")
    medium, = array(db, f"SELECT page_id FROM read_csv_auto('{SAMPLE}/pages.csv')")
    core, expanded = np.zeros(n,bool),np.zeros(n,bool)
    core[positions(ids,small)] = True
    expanded[positions(ids,medium)] = True
    check(core.sum()==9947 and expanded.sum()==100000 and expanded[core].all(), "Broken nested sample")
    scopes = [("core",core),("enriched",expanded),("full",np.ones(n,bool))]
    cohorts, coverage, ccdf, assoc = [],[],[],[]
    for name, mask in scopes:
        internal = mask[source] & mask[target]
        supported = internal.sum()
        cohorts.append(dict(scope=name, nodes=mask.sum(), internal_edges=supported,
            full_out_edges=out[mask].sum(), internal_fraction=supported/out[mask].sum(),
            mean_out=out[mask].mean(), median_out=np.median(out[mask]), median_in=np.median(ind[mask]),
            active_sources=active[mask].sum(), active_fraction=active[mask].mean(),
            source_clicks=traffic[mask].sum(), source_share=traffic[mask].sum()/events.sum(),
            pagerank_mass=pr[mask].sum(), zero_out=(out[mask]==0).sum()))
        for origin, origin_mask in scopes:
            if origin_mask.sum()>mask.sum():
                continue
            base = origin_mask[s]
            ok = base & live & mask[t]
            coverage.append(dict(sources=origin, destinations=name, pairs=base.sum(), clicks=events[base].sum(),
                linked_pairs=ok.sum(), linked_clicks=events[ok].sum(), pair_coverage=ok.sum()/base.sum(),
                click_coverage=events[ok].sum()/events[base].sum(),
                lost_boundary=events[base&live&~mask[t]].sum(), absent_full=events[base&~live].sum()))
        for feature, vector in [('in',ind),('out',out),('traffic',traffic)]:
            values=vector[mask]
            levels, freq = np.unique(values,return_counts=True)
            threshold=np.unique(np.geomspace(1,max(levels),160).astype(int))
            cumulative=np.cumsum(freq[::-1])[::-1]
            for x, number in zip(threshold,cumulative[np.searchsorted(levels,threshold)]):
                ccdf.append(dict(scope=name,measure=feature,minimum=x,count=number,share=number/mask.sum()))
    check(cohorts[1]['internal_edges']==2523019 and cohorts[1]['full_out_edges']==3073355, "100K mismatch")
    check(all(r['linked_clicks']+r['lost_boundary']+r['absent_full']==r['clicks'] for r in coverage),
          "Coverage partition failed")
    table("cohorts",cohorts)
    table("coverage",coverage)
    table("ccdf",ccdf)
    print("Traffic concentration and midrank correlations", flush=True)
    table("distributions", quantiles(dict(indegree=ind,outdegree=out,global_pagerank=pr,
        source_clicks=traffic, destination_clicks=incoming, observed_source_clicks=traffic[active],
        observed_pairs_per_source=pairs[active], pair_clicks=events)))
    for label, values in [('incoming',incoming), ('outgoing',traffic)]:
        for scope, mask in [('all',np.ones(n,bool)),('positive',values>0)]:
            for feature, x in [('in_degree',ind),('out_degree',out),('pagerank',pr)]:
                assoc.append(dict(traffic=label,scope=scope,feature=feature,n=mask.sum(),
                                  spearman=relatedness(x[mask],values[mask])))
    table("correlations",assoc)
    concentration=[]
    for name,x in [('sources',traffic[active]),('destinations',incoming[incoming>0]),('pairs',events)]:
        ordered = np.sort(x)[::-1]
        for f in (.001,.01,.05,.1,.2,.5,1):
            k=math.ceil(len(x)*f)
            concentration.append(dict(unit=name,top_fraction=f,top_count=k,total=len(x),
                                      share=ordered[:k].sum()/ordered.sum()))
    table("concentration",concentration)
    bands=[]
    for low,high in [(0,1),(1,50),(50,100),(100,200),(200,1000),(1000,None)]:
        group=(traffic>=low) & ((traffic<high) if high else True)
        bands.append(dict(low=low,upper_exclusive=high,n=group.sum(),with_links=(out[group]>0).sum(),
            out_5_to_500=((out[group]>=5)&(out[group]<=500)).sum(), clicks=traffic[group].sum(),
            observed_pairs=pairs[group].sum(), linked_clicks=linked[group].sum()))
    table("history",bands)
    return dict(inputs=inputs, stats=stats, numpy=np.__version__, scipy=scipy.__version__,
                duckdb=duckdb.__version__, months=MONTHS)


if __name__ == "__main__":
    with duckdb.connect() as con:
        report = run(con)
    (OUT/"summary.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps({k:v for k,v in report["stats"].items() if k!="raw_audits"}))
