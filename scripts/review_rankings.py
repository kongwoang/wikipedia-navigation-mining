"""Exploratory sensitivity checks after the original five monthly outcomes were known."""
import numpy as np

from wikinav.course_graph import prestige, local_scores
from wikinav.course_walks import adjacency, REPORT
from wikinav.evaluation import evaluate_source
from wikinav.full_crawl import ROOT, check, table
from wikinav.full_evaluate import DISC, Scoring, load, ranking, weighted
from wikinav.full_predict import (diagnostics, features, labels, load_graph, lookup,
                                  order, source_list, verify_seal)

DEST = ROOT/"reports/final_report_original_template/tables/followup"
GRID = (0., .25, .5, .75, 1.)


def blend(cycles, pos, fraction):
    """Sum-normalize both signals. Empty cycles make no distinctions."""
    cy = cycles/cycles.sum() if cycles.sum() else cycles
    return fraction*cy + (1.-fraction)*pos


def select(g, a, at):
    dev, weights, _ = source_list("dev")
    obs = labels("2026-06",dev)[0]
    pairs = lookup(g,dev)
    index = np.full(len(g["ids"]),-1,np.int32)
    scores, w = {}, []
    diag = diagnostics()
    for u, idx, weight in zip(dev,np.searchsorted(g["ids"],dev),weights):
        if u not in obs:
            continue
        name, names, f, targets, _ = features(g,int(idx),pairs,diag)
        cy = local_scores(a,at,idx,targets,index)[1]
        def metric(pred):
            return evaluate_source(name,names,pred,obs[u]).all_metrics["ndcg@10"]
        def score(val):
            return metric(order(name,names,val))
        cnt = f["count"]
        candidates = {"count":score(cnt), "ppr1":score(cnt+f["ppr_local"]),
                      "ppr10":score(cnt+10*f["ppr_local"]),
                      "position10":score(cnt+10*f["count_position"])}
        # Stable second sort by count preserves the secondary ranking within ties.
        by_id = dict(zip(names,cnt))
        for alpha in GRID:
            secondary = order(name,names,blend(cy,f["count_position"],alpha))
            candidates[f"mix_{alpha}"] = metric(sorted(secondary,key=lambda v:-by_id[v]))
        for key,val in candidates.items():
            scores.setdefault(key,[]).append(val)
        w.append(weight)
    means = {k:float(np.average(v,weights=w)) for k,v in scores.items()}
    best = max(means[f"mix_{x}"] for x in GRID)
    choice = next(x for x in GRID if means[f"mix_{x}"] >= best-1e-12)
    check(len(w)==977,"June panel")
    table(DEST/"june.csv",[dict(rule=k,ndcg=v,n=len(w)) for k,v in means.items()])
    print("June",means,"selected",choice,flush=True)
    return choice


def expected_random(sc):
    # Under a uniform permutation, each candidate has probability 1/k at every slot.
    return sc.bins(sc.gain)/sc.depth*np.cumsum(DISC)[np.minimum(sc.depth,10)-1]/sc.idcg


def intervals(p,sc,methods):
    """July paired contrasts against the conditional expectation or the same Count ranking."""
    pairs = [(k,"random_mean") for k in ("indegree","pagerank","hits_global","ppr_local","reverse_pr")]
    pairs += [(k,"count") for k in ("count_lowpr","count_highpr")]
    diffs = np.column_stack([methods[a]-methods[b] for a,b in pairs])
    rng = np.random.default_rng(962026)
    strata = [np.flatnonzero(p["stratum"]==s) for s in np.unique(p["stratum"])]
    samples = []
    for j in range(0,5000,50):
        weights = np.zeros((50,sc.n))
        for i in range(50):
            for ix in strata:
                weights[i,ix] = np.bincount(rng.integers(len(ix),size=len(ix)),minlength=len(ix))
        weights *= sc.ok*sc.w
        samples.append(weights@diffs/weights.sum(axis=1,keepdims=True))
    low,high = np.quantile(np.vstack(samples),[.025,.975],axis=0)
    table(DEST/"random_comparison.csv",[dict(rule=a,reference=b,
          delta=weighted(diffs[:,i],sc.ok*sc.w),lo=low[i],hi=high[i]) for i,(a,b) in enumerate(pairs)])


def main():
    verify_seal()
    DEST.mkdir(exist_ok=True)
    p,g = load(),load_graph()
    a = adjacency(g)
    at = a.T.tocsr()
    choice = select(g,a,at)
    pr = prestige(a)[0][np.searchsorted(g["ids"],p["dst"])]
    with np.load(REPORT/"orders.npz") as z:
        extra = {key:z[key] for key in ("pagerank","indegree","hits_global","cycle3")}
    cnt = p["train"].astype(float)
    group = p["group"]
    tie = ranking(p,p["uniform"])
    def rank_secondary(x):
        return np.lexsort((tie,-x,-cnt,group))
    check(np.array_equal(np.lexsort((tie,-pr,group)),extra["pagerank"]),"PageRank replay")
    check(np.array_equal(rank_secondary(np.zeros(len(cnt))),p["count"]),"Count replay")
    # Reconstruct local cycle counts by the middle-edge test on the May graph.
    dest = np.searchsorted(g["ids"],p["dst"])
    index = np.full(a.shape[0],-1,np.int32)
    cy = np.zeros(len(cnt))
    mix = np.zeros_like(cy)
    for i,u in enumerate(np.searchsorted(g["ids"],p["src"])):
        sl = slice(*p["ptr"][i:i+2])
        cy[sl] = local_scores(a,at,u,dest[sl],index)[1]
        position = 1./p["place"][sl]
        mix[sl] = blend(cy[sl],position/position.sum(),choice)
    check(np.array_equal(np.lexsort((tie,-cy,group)),extra["cycle3"]),"Cycles replay")
    per = {k:p[k] for k in ("count","uniform","count_position","count_ppr","ppr_local")}
    per.update(extra,reverse_pr=np.lexsort((tie,pr,group)),count_lowpr=rank_secondary(-pr),
               count_highpr=rank_secondary(pr),count_cycles=rank_secondary(cy),
               count_mix=rank_secondary(mix),count_order=rank_secondary(1./p["place"]))
    for key,perm in per.items():
        if key.startswith("count") and key != "count_position":
            check(np.array_equal(cnt[perm],cnt[p["count"]]),f"Count reordering for {key}")
    counts = lookup(g,p["src"])
    rows = []
    for month in [f"2026-{m:02}" for m in range(7,12)]:
        sc = Scoring(p,labels(month,p["src"])[0],counts)
        methods = {"random_mean":expected_random(sc)}
        novelty = {}
        for name,perm in per.items():
            # July motivated the cycle hybrid. Leave that month out of this comparison.
            if month=="2026-07" and name in ("count_cycles","count_mix","count_order"):
                continue
            metric = sc.score(ranking(p,perm)[sc.indices])
            methods[name] = metric["ndcg"]
            novelty[name] = metric["unseen10"]
        if month=="2026-07":
            intervals(p,sc,methods)
        for key,value in methods.items():
            zero = sc.ok & (p["stratum"]=="zero")
            rows.append(dict(month=month,rule=key,n=int(sc.ok.sum()),zero_n=int(zero.sum()),
                             ndcg=weighted(value,sc.w*sc.ok),zero=weighted(value,sc.w*zero),
                             unseen=weighted(novelty[key],sc.w*(sc.novel>0)) if key in novelty else ""))
    table(DEST/"rankings.csv",rows)
    print("Finished",len(rows),"rows")


if __name__ == "__main__":
    main()
