"""Paired July traffic crawl at 100k on two graph inventories and a Main Page ablation."""
import csv
from concurrent.futures import ProcessPoolExecutor

import duckdb
import numpy as np

from review_rankings import DEST
from review_union import CACHE, union_graph
from wikinav.full_crawl import PLAN, WORK, TRAIN, table, check, traverse
from wikinav.full_predict import labels, load_graph, lookup, verify_seal
from wikinav.full_evaluate import Scoring, load, ranking, weighted


def adjusted(g):
    # Remove only outgoing transitions from the Main Page, ID 2.
    t, mass = duckdb.execute("select t, sum(n)::bigint from read_parquet(?) where s=2 group by t",
                             [str(TRAIN)]).fetchnumpy().values()
    pop = g["pop"].copy()
    pop[np.searchsorted(g["ids"], t)] -= mass
    check(pop.min() >= 0, "Traffic underflow")
    return pop, len(t), int(mass.sum())


def visit(seed):
    g = load_graph()
    cat = np.load(WORK/f"catalog-{seed}.npy").tolist()
    pop = g["pop"].tolist()
    ablated = adjusted(g)[0].tolist()
    ptr = g["ptr"].tolist()
    b = union_graph()
    rows = []
    for name, indptr, indices, popularity in [
        ("static",ptr,g["edges"],pop), ("without_main",ptr,g["edges"],ablated),
        ("expanded",b.indptr.tolist(),b.indices,pop)
    ]:
        order, log = traverse("train_popularity",seed,cat,indptr,memoryview(indices),
                              popularity,PLAN["starts"],[100000])
        if name == "static":
            check(np.array_equal(order,np.load(WORK/f"order-train_popularity-{seed}.npy")[:100000]),
                  "Original visit order changed")
        rows.append((name,seed,order,log[0]["restarts"]))
    print("Scanned", seed, flush=True)
    return rows


def main():
    verify_seal()
    p,g = load(),load_graph()
    obs = labels("2026-07",p["src"])[0]
    counts = lookup(g,p["src"])
    sc = Scoring(p,obs,counts)
    w = sc.w*sc.ok
    pop,n,mass = adjusted(g)
    check(2 not in p["src"], "Main Page included")
    tie = ranking(p,p["uniform"])
    terms = np.searchsorted(g["ids"],p["dst"])
    comparisons = []
    for model in ["popularity","count_pop"]:
        scores = []
        for original,values in [(True,g["pop"]), (False,pop)]:
            signal = values[terms].astype(float)
            if model == "count_pop":
                signal += 1
                totals = np.add.reduceat(signal,p["ptr"][:-1])
                signal = p["train"] + 10*signal/totals[p["group"]]
            perm = np.lexsort((tie,-signal,p["group"]))
            if original:
                check(np.array_equal(perm,p[model]), "Popularity replay")
            scores.append(weighted(sc.score(ranking(p,perm)[sc.indices])["ndcg"], w))
        comparisons.append(dict(rule=model,targets=n,mass=mass,original=scores[0],without=scores[1]))
    print(comparisons, flush=True)
    table(DEST/"main_page.csv",comparisons)
    records = {}
    for name in ("static","expanded"):
        if name=="expanded":
            with np.load(CACHE/"reference.npz") as archive:
                check(np.array_equal(archive["src"],p["src"]), "Panel changed")
                ptr, dst = archive["ptr"], archive["dst"]
            group = np.repeat(np.arange(len(p["src"])),np.diff(ptr))
            # Rows are already in decreasing Count order. Only NDCG and the ceiling are used.
            q = dict(src=p["src"], weight=p["weight"],ptr=ptr,dst=dst,group=group,
                     place=np.arange(len(dst))-ptr[group]+1, train=np.zeros(len(dst),np.int32),
                     count=np.arange(len(dst)))
            scorer = Scoring(q,obs,counts)
        else:
            q,scorer = p,sc
        metrics = scorer.score(ranking(q,q["count"])[scorer.indices])
        records[name] = (q,scorer,metrics,np.searchsorted(g["ids"],q["dst"]))
    src = np.searchsorted(g["ids"],p["src"])
    rows = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for result in pool.map(visit,PLAN["seeds"]):
            for name,seed,order,restarts in result:
                q,scorer,metrics,idx = records["expanded" if name=="expanded" else "static"]
                mask = np.zeros(len(g["ids"]),bool)
                mask[order] = True
                seen = mask[src]
                keep = mask[idx]&seen[q["group"]]
                closed = scorer.score(ranking(q,q["count"],keep)[scorer.indices])["ndcg"]
                rows.append(dict(graph=name,seed=seed,restarts=restarts,reach=weighted(seen,w),
                                 closed=weighted(closed,w),open=weighted(seen*metrics["ndcg"],w),
                                 full=weighted(metrics["ndcg"],w),oracle=weighted(metrics["ceiling"],w)))
    table(DEST/"traffic_july.csv",rows)
    for name in ["static","expanded","without_main"]:
        group = [r for r in rows if r["graph"]==name]
        print(name,{k:np.mean([r[k] for r in group]).item() for k in rows[0] if k!="graph"})

    with (DEST/"budget_means.csv").open() as f:
        july = [r for r in csv.DictReader(f) if r["month"]=="2026-07"]
    for pol in PLAN["policies"]:
        series = [r for r in july if r["policy"]==pol]
        print(pol, next(r["budget"] for i,r in enumerate(series)
                         if min(float(t["seed_min"]) for t in series[i:]) >= .9))


if __name__ == "__main__":
    main()
