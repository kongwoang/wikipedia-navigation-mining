"""Independently score every course ordering and check the published table means."""
import csv
import json
import math
from pathlib import Path

import numpy as np

from wikinav.course_predict import verify
from wikinav.course_walks import CFG, OUT, REPORT
from wikinav.full_crawl import check
from wikinav.full_evaluate import load
from wikinav.full_predict import R, labels
from wikinav.utils import file_digest


def scalar(dest, truth, ideal):
    hits = 0
    ap = dcg = rr = 0.
    top = 0
    for rank, t in enumerate(dest, 1):
        if t not in truth:
            continue
        hits += 1
        ap += hits / rank
        if rank <= 10:
            top += 1
            if top == 1:
                rr = 1 / rank
            dcg += math.log2(1 + truth[t]) / math.log2(1 + rank)
    n = len(truth)
    return dcg/ideal, top/10, top/n, 2*top/(10+n), ap/n, rr


def run():
    seal = verify()
    audit = json.loads((REPORT / 'evaluation.json').read_text())
    check(seal['timestamp'] < audit['started'] < audit['finished'], 'Chronology')
    for name, digest in audit['sha256'].items():
        check(file_digest(REPORT/name) == digest, name)
    p = load()
    with np.load(OUT / 'orders.npz') as z:
        p.update(dict(z))
    models = R['models'] + seal['models']
    with (REPORT / 'ranking.csv').open() as f:
        ref = {(r['month'],r['model'],r['scope']):r for r in csv.DictReader(f)}
    metrics = ['ndcg','precision10','recall10','f1_10','map','mrr']
    worst = 0.
    checks = 0
    for month in CFG['months']:
        truth, _ = labels(month, p['src'])
        active = [i for i,u in enumerate(p['src']) if u in truth]
        out = np.empty((len(active), len(models), len(metrics)))
        for j,i in enumerate(active):
            source = p['src'][i]
            labels_i = truth[source]
            ideal = sum(math.log2(1+y) / math.log2(2+k)
                        for k,y in enumerate(sorted(labels_i.values(),reverse=True)[:10]))
            sl = slice(*p['ptr'][i:i+2])
            dest = list(map(str,p['dst'][sl]))
            for k,m in enumerate(models):
                ranked = [dest[x] for x in (p[m][sl] - sl.start).tolist()]
                out[j,k] = scalar(ranked, labels_i, ideal)
                checks += 1
        strata = p['stratum'][active]
        weights = p['weight'][active]
        for scope in ['all','zero','low','medium','high']:
            mask = strata==scope if scope!='all' else np.ones(len(active),bool)
            means = np.average(out[mask],axis=0,weights=weights[mask])
            for k,m in enumerate(models):
                row = ref[month,m,scope]
                check(int(row['observed'])==mask.sum(), 'Wrong denominator')
                worst = max(worst,max(abs(means[k,j]-float(row[key])) for j,key in enumerate(metrics)))
        # Exploratory within-stratum comparison among observed sources only.
        if month==CFG['primary']:
            diff = out[strata=='zero',models.index('cycle3'),0] - out[strata=='zero',models.index('count_position'),0]
            means = np.random.default_rng(CFG['bootstrap_seed']).choice(diff,(CFG['draws'],len(diff))).mean(axis=1)
            subgroup = dict(contrast='cycle3-count_position',scope='zero',n=len(diff),
                            delta=float(diff.mean()),wins=int((diff>1e-12).sum()),losses=int((diff< -1e-12).sum()),
                            lower95=float(np.quantile(means,.025)),upper95=float(np.quantile(means,.975)))
        print(month, checks, worst, flush=True)
    check(worst < 1e-12, 'Independent calculation differs from exported tables')
    summary = dict(scalar_checks=checks, metrics=metrics, max_error=worst, subgroup=subgroup,
                   verifier_sha256=file_digest(Path(__file__)))
    (REPORT / 'verification.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__ == '__main__':
    run()
