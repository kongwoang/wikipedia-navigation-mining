"""Paired exploratory comparisons of fixed course rankings, including full-list AP."""
from datetime import datetime, timezone
import csv
import json

import numpy as np

from .course_predict import verify
from .course_walks import CFG, OUT, REPORT
from .full_crawl import PLAN, REPORT as ORIGINAL, check, table
from .full_evaluate import Scoring, LEVELS, load, ranking, weighted
from .full_predict import R, labels, lookup
from .utils import file_digest


def retrieval(sc, ranks):
    """Binary published relevance. Include off-list targets in recall and AP."""
    order = np.lexsort((ranks, sc.g))
    groups = sc.g[order]
    positions = ranks[order]
    discoveries = np.arange(1, len(order)+1) - (sc.ends-sc.sizes)[groups]
    ap = np.bincount(
        groups, weights=discoveries/positions, minlength=sc.n) / sc.per_pair
    hits = sc.bins(ranks <= 10)
    return dict(precision10=hits/10., f1_10=2*hits/(10+sc.pairs), map=ap)


def paired(sc, scores):
    pairs = [('hits_root','hits_global'), ('pagerank','indegree'), ('n2v_static','ppr_local'),
             ('n2v_weighted','n2v_static'), ('n2v_weighted','markov'), ('fusion','markov'),
             ('markov','count'), ('count_position','markov'), ('combsum','markov'),
             ('borda','markov'), ('reciprocal','markov'), ('cycle3','ppr_local')]
    x = np.column_stack([scores[a] - scores[b] for a,b in pairs])
    w = sc.ok * sc.w
    point = w @ x / w.sum()
    parts = [np.flatnonzero(sc.p['stratum'] == s) for s in LEVELS]
    rng = np.random.default_rng(CFG['bootstrap_seed'])
    draws = []
    for start in range(0, CFG['draws'], 64):
        n = min(64, CFG['draws']-start)
        times = np.zeros((n, sc.n))
        for row in times:
            for g in parts:
                row[g] = np.bincount(rng.integers(len(g), size=len(g)), minlength=len(g))
        weights = times * w
        draws.append((weights @ x) / weights.sum(axis=1)[:,None])
    low, high = np.quantile(np.concatenate(draws), [.025,.975], axis=0)
    return [dict(a=a, b=b, delta=point[j], lower95=low[j], upper95=high[j],
                 wins=int(np.sum(sc.ok & (x[:,j]>1e-12))),
                 losses=int(np.sum(sc.ok & (x[:,j]<-1e-12)))) for j,(a,b) in enumerate(pairs)]


def crawl(sc, scores):
    p = sc.p
    rows = []
    with (ORIGINAL / 'curves.csv').open() as f:
        ref = {(r['policy'],int(r['budget']),r['mode']):float(r['ndcg'])
               for r in csv.DictReader(f) if r['month']==CFG['primary']}
    for i, policy in enumerate(PLAN['policies']):
        stages = p['stages'][i*len(PLAN['seeds']):(i+1)*len(PLAN['seeds'])]
        for j,budget in enumerate(PLAN['budgets']):
            for model in ['count','count_position']:
                closed, opened = [], []
                for stage in stages:
                    seen = stage[:sc.n] <= j
                    keep = stage[sc.n:] <= j
                    ranks = ranking(p,p[model],keep)[sc.indices]
                    value = sc.score(ranks)['ndcg']
                    closed.append(weighted(value*seen, sc.ok*sc.w))
                    opened.append(weighted(scores[model]*seen, sc.ok*sc.w))
                for mode, values in [('closed',closed), ('open',opened)]:
                    value = np.mean(values)
                    if model=='count':
                        check(abs(value - ref[policy,budget,mode]) < 1e-12, 'Crawl baseline changed')
                    rows.append(dict(policy=policy,budget=budget,mode=mode,model=model,ndcg=value,
                                     min_seed=min(values),max_seed=max(values)))
    return rows


def analyze():
    seal = verify()
    start = datetime.now(timezone.utc).isoformat()
    check(start > seal['timestamp'], 'Chronology')
    p = load()
    with np.load(OUT / 'orders.npz') as z:
        check(set(z.files)==set(seal['models']), 'Missing rankings')
        p.update(dict(z))
    models = R['models'] + seal['models']
    for m in models:
        check(np.array_equal(np.sort(p[m]),np.arange(len(p['dst']))) and
              np.array_equal(p['group'][p[m]], p['group']), f'Bad order {m}')
    duplicates = [(a,b) for j,a in enumerate(models) for b in models[:j]
                  if np.array_equal(p[a],p[b])]
    counts = lookup(None, p['src'])
    rows = []
    with (ORIGINAL / 'ranking.csv').open() as f:
        ref = {(r['month'],r['model'],r['scope']):r for r in csv.DictReader(f)}
    for month in CFG['months']:
        obs, _ = labels(month,p['src'])
        sc = Scoring(p,obs,counts)
        scores = {}
        for m in models:
            ranks = ranking(p,p[m])[sc.indices]
            metric = sc.score(ranks)
            scores[m] = metric['ndcg']
            extra = retrieval(sc,ranks)
            for scope in ['all',*LEVELS]:
                mask = np.ones(sc.n,bool) if scope=='all' else p['stratum']==scope
                wt = sc.w * sc.ok * mask
                row = dict(month=month,model=m,scope=scope,observed=int(np.sum(wt>0)))
                for k in ['ndcg','recall10','mrr']:
                    row[k] = weighted(metric[k],wt)
                row.update({k:weighted(values,wt) for k,values in extra.items()})
                row['unseen_recall10'] = weighted(metric['unseen10'],wt*(sc.novel>0))
                if m in R['models']:
                    check(abs(row['ndcg'] - float(ref[month,m,scope]['ndcg'])) < 1e-12, 'v1 changed')
                rows.append(row)
        if month == CFG['primary']:
            table(REPORT / 'paired.csv', paired(sc,scores))
            table(REPORT / 'budget.csv', crawl(sc,scores))
        print(month, int(sc.ok.sum()), flush=True)
    table(REPORT / 'ranking.csv', rows)
    record = dict(started=start, finished=datetime.now(timezone.utc).isoformat(),
                  models=len(models), identical_orders=duplicates,
                  sha256={name:file_digest(REPORT/name) for name in
                          ('seal.json','ranking.csv','budget.csv','paired.csv')})
    (REPORT / 'evaluation.json').write_text(json.dumps(record,indent=2) + '\n')


if __name__ == '__main__':
    analyze()
