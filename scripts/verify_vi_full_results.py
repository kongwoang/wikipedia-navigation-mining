"""Cross-check sealed predictions with direct filtering and scalar ranking metrics."""
import csv
import json
from itertools import product
from pathlib import Path

import numpy as np

from wikinav.evaluation import evaluate_source
from wikinav.full_crawl import CFG, REPORT, WORK, PLAN, check
from wikinav.full_predict import verify_seal, labels, source_list
from wikinav.utils import file_digest


def verify():
    seal=verify_seal()
    ev=json.loads((REPORT/'evaluation.json').read_text())
    check(ev['finished']>=ev['started']>seal['timestamp'],'Timeline violation')
    check(file_digest(REPORT/'freeze.json')==ev['freeze_sha256'],'Freeze changed')
    check(file_digest(Path(__file__).resolve().parents[1]/'src/wikinav/full_evaluate.py')==
          ev['evaluator_sha256'],'Evaluator changed')
    for f,h in ev['tables'].items():
        check(file_digest(REPORT/f'{f}.csv')==h,'Table changed')
    for f,h in ev['scores'].items():
        check(file_digest(WORK/f)==h,'Score array changed')
    with np.load(WORK/'predictions.npz') as data:
        p=dict(data)
    ids=np.load(WORK/'ids.npy')
    src,w,tier=source_list('evaluation')
    check(np.array_equal(src,p['src']),'Panel order')
    n=len(src)
    sizes=np.load(WORK/'sizes.npy')
    endpoints=np.searchsorted(ids,np.r_[src,p['dst']])
    srcidx=endpoints[:n]
    dstidx=endpoints[n:]
    views=[]
    logs=list(csv.DictReader((REPORT/'traversal.csv').open()))
    by_key={(r['policy'],int(r['seed']),int(r['budget'])):r for r in logs}
    check(len(logs)==len(by_key)==280,'Duplicate or incomplete checkpoints')
    for k,(policy,seed) in enumerate(product(PLAN['policies'],PLAN['seeds'])):
        order=np.load(WORK/f'order-{policy}-{seed}.npy')
        check(len(np.unique(order))==max(PLAN['budgets'])==len(order),'Visit count')
        check(np.array_equal(order[:20],np.load(WORK/f'catalog-{seed}.npy')[:20]),'Roots')
        view=np.zeros(len(ids),bool)
        mass=np.cumsum(sizes[order])
        for j,b in enumerate(PLAN['budgets']):
            view[order[:b]]=True
            log=by_key[policy,seed,b]
            check(log['policy']==policy and int(log['seed'])==seed and int(log['budget'])==b
                  and int(log['bytes_read'])==mass[b-1], 'Traversal log')
            check(np.array_equal(view[endpoints],p['stages'][k]<=j),'Invalid prefix')
            if policy==PLAN['primary_policy'] and b==PLAN['primary_budget']:
                views.append(view.copy())
    ref=list(csv.DictReader((REPORT/'contrasts.csv').open()))
    rows=list(csv.DictReader((REPORT/'ranking.csv').open()))
    models=CFG['ranking']['models']
    checks=0
    masks=0
    worst=0.
    for audit in ev['audits']:
        m=audit['month']
        truth, info=labels(m,src)
        # SQL GROUP BY without ORDER BY does not define the order of the three type rows.
        for ledger in (info, audit):
            ledger['types'].sort(key=lambda r:r['type'])
        check(all(audit[k]==v for k,v in info.items()),'Label audit mismatch')
        with np.load(WORK/f'scores-{m}.npz') as saved:
            a=dict(saved)
        active=np.array([u in truth for u in src])
        check(np.array_equal(active,a['observed']),'Label availability')
        for i in np.flatnonzero(active):
            u=src[i]
            x,y=p['ptr'][i:i+2]
            candidates=list(map(str,p['dst'][x:y]))
            expected=truth[u]
            for model in models:
                perm=p[model][x:y]
                ranking=[str(j) for j in p['dst'][perm[:20]]]
                score=evaluate_source(str(u),candidates,ranking,expected).all_metrics['ndcg@10']
                worst=max(worst,abs(score-a[model][i]))
                checks+=1
            perm=p['count'][x:y]
            for j,view in enumerate(views):
                difference=0.
                if view[srcidx[i]]:
                    keep=perm[view[dstidx[perm]]]
                    allowed=list(map(str,p['dst'][keep]))
                    closed=evaluate_source(str(u),allowed,allowed[:20],expected).all_metrics['ndcg@10']
                    difference=a['count'][i]-closed
                worst=max(worst,abs(a['bfs_delta'][i,j]-difference))
                masks+=1
        for model in models:
            row,=[r for r in rows if r['month']==m and r['model']==model and r['scope']=='all']
            worst=max(worst,abs(np.average(a[model][active],weights=w[active])-float(row['ndcg'])))
        gain=a['count_ppr']-a['count']
        sparse=np.isin(tier,['zero','low'])
        def mean(x,group):
            mask=active&group
            return np.average(x[mask],weights=w[mask])
        points=[mean(gain,active),mean(gain,sparse)-mean(gain,~sparse),mean(a['bfs_delta'].mean(axis=1),active)]
        for key,value in zip(CFG['inference']['contrasts'],points):
            row,=[r for r in ref if r['contrast']==key and r['month']==m]
            worst=max(worst,abs(value-float(row['delta'])))
        print(m,checks,masks,worst,flush=True)
    check(worst<1e-12,'Scalar replay mismatch')
    record=dict(sealed_before_evaluation=True,visit_prefixes=len(logs),model_source_month_checks=checks,
                bfs_source_seed_month_checks=masks,largest_absolute_error=worst,
                verifier_sha256=file_digest(Path(__file__)))
    (REPORT/'verification.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    verify()
