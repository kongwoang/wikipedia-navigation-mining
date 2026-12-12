"""Design-weighted full-denominator scoring and paired source/seed resampling."""
import itertools
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np

from .full_crawl import WORK, REPORT, CFG, PLAN, check, clock, elapsed, table
from .full_predict import labels, verify_seal, source_list, lookup, R
from .utils import file_digest

INF=CFG['inference']
LEVELS=CFG['panels']['names']
DISC=1/np.log2(np.arange(2.,12.))
MODEL_KEYS=R['models']


def load():
    with np.load(WORK/'predictions.npz') as z:
        p=dict(z)
    src,w,tiers=source_list('evaluation')
    for name,x in [('src',src),('weight',w),('stratum',tiers)]:
        check(np.array_equal(p[name],x),'Changed panel')
    p['group']=np.repeat(np.arange(len(src)),np.diff(p['ptr']))
    p['place']=np.arange(len(p['dst']))-p['ptr'][p['group']]+1
    check(not (p['dst']==src[p['group']]).any(),'Self loop')
    for model in MODEL_KEYS:
        check(np.array_equal(np.sort(p[model]),np.arange(len(p['dst']))) and
              np.array_equal(p['group'][p[model]],p['group']),f'Invalid permutation {model}')
    return p


def ranking(p,perm,available=None):
    """Return 1-based rank in a source's filtered list, 0 if missing."""
    result=np.zeros(len(perm),np.int32)
    if available is None:
        result[perm]=p['place']
    else:
        keep=available[perm]
        prefix=np.cumsum(keep,dtype=np.int32)
        before=np.r_[np.int32(0),prefix[p['ptr'][1:-1]-1]]
        result[perm]=(prefix-before[p['group']])*keep
    return result


def weighted(x,w):
    return float(np.sum(x*w)/w.sum()) if w.sum() else None


class Scoring:
    def __init__(self,p,truth,counts):
        self.p=p
        self.n=len(p['src'])
        self.depth=np.diff(p['ptr'])
        self.w=p['weight']
        self.mass=np.zeros(self.n)
        self.pairs=np.zeros(self.n)
        self.idcg=np.ones(self.n)
        self.novel=np.zeros(self.n)
        self.y=np.zeros(len(p['dst']),dtype='int64')
        for i,u in enumerate(p['src']):
            if u not in truth:
                continue
            record=truth[u]
            values=sorted(record.values(),reverse=True)
            self.pairs[i]=len(values)
            self.mass[i]=sum(values)
            self.idcg[i]=sum(np.log2(1+np.array(values[:10]))*DISC[:len(values)])
            self.novel[i]=sum(t.startswith('oov:') or (int(u),int(t)) not in counts for t in record)
            a,b=p['ptr'][i:i+2]
            self.y[a:b]=[record.get(str(t),0) for t in p['dst'][a:b]]
        self.ok=self.pairs>0
        self.indices=np.flatnonzero(self.y)
        self.g=p['group'][self.indices]
        self.values=self.y[self.indices]
        self.gain=np.log2(1.+self.values)
        self.unseen=p['train'][self.indices]==0
        self.ideal=np.lexsort((-self.values,self.g))
        self.sizes=self.bins(np.ones(len(self.g))).astype(int)
        self.possible=self.sizes>0
        self.ends=np.cumsum(self.sizes)
        self.per_pair=np.maximum(1,self.pairs)
        self.per_mass=np.maximum(1,self.mass)

    def bins(self,weights):
        return np.bincount(self.g,weights=weights,minlength=self.n)

    def score(self,ranks,capable=None):
        # Only a static candidate that survives the mask can have a positive rank.
        eligible=ranks>0 if capable is None else capable
        r=np.where(ranks>0,ranks,9999)
        hit=r<=10
        dcg=self.bins(self.gain*DISC[np.minimum(r,10)-1]*hit)
        ideal_prefix=np.cumsum(eligible[self.ideal])
        start=np.r_[0,ideal_prefix][self.ends-self.sizes]
        ideal_rank=np.empty_like(ideal_prefix)
        ideal_rank[self.ideal]=ideal_prefix-start[self.g[self.ideal]]
        best=self.bins(self.gain*DISC[np.clip(ideal_rank,1,10)-1]*eligible*(ideal_rank<=10))
        first=np.full(self.n,9999)
        np.minimum.at(first,self.g,r)
        out=dict(ndcg=dcg/self.idcg,ceiling=best/self.idcg,
                 mrr=(first<=10)/first, mass10=self.bins(self.values*hit)/self.per_mass,
                 unseen10=self.bins(self.unseen*hit)/np.maximum(1,self.novel),
                 neligible=self.bins(eligible),meligible=self.bins(self.values*eligible))
        for k in R['recall_at']:
            out[f'recall{k}']=self.bins(r<=k)/self.per_pair
        check(np.all(dcg<=best+1e-10) and np.all(best<=self.idcg+1e-10)
              and np.all(out['neligible']<=self.pairs),'Ceiling or coverage violation')
        return out

    def summary(self,metrics,served,mask=None):
        if mask is None:
            mask=np.ones(self.n,bool)
        active=mask & self.ok
        new=active & (self.novel>0)
        wt=active*self.w
        check(wt.sum()>0,'No observable sources')
        result=dict(n=int(mask.sum()),observed=int(active.sum()),label_pairs=int(self.pairs[active].sum()),
                    label_mass=int(self.mass[active].sum()),returned=int((served&mask).sum()),
                    no_candidates_observed=int((active&~served).sum()),
                    served=weighted(served,self.w*mask),unseen_sources=int(new.sum()),
                    unseen_share=weighted(new,wt),unseen_recall10=weighted(metrics['unseen10'],self.w*new),
                    pair_coverage=weighted(metrics['neligible']/self.per_pair,wt*self.pairs),
                    mass_coverage=weighted(metrics['meligible']/self.per_mass,wt*self.mass),
                    sample_mean=float(metrics['ndcg'][active].mean()),
                    traffic_ndcg=weighted(metrics['ndcg'],wt*self.mass))
        for k in ['ndcg','ceiling','recall5','recall10','recall20','mass10','mrr']:
            result[k]=weighted(metrics[k],wt)
        return result


def gate(metrics,seen):
    return {k:v*seen for k,v in metrics.items()}


def contrasts(p,sc,model_scores,crawl_delta,month):
    """One joint resampling plan per month, preserving the row and seed pairing."""
    n=len(p['src'])
    groups=[np.flatnonzero(p['stratum']==s) for s in LEVELS]
    low=np.isin(p['stratum'],LEVELS[:2])
    rng=np.random.Generator(np.random.PCG64(INF['bootstrap_seed']))
    ns=len(PLAN['seeds'])
    v=np.stack([model_scores[m] for m in ['count_ppr','count','count_pop','count_position','count_shuffled']],axis=1)
    def compute(weight,seeds):
        left=weight*low
        right=weight*(~low)
        den=weight.sum(axis=1)
        means=(weight@v)/den[:,None]
        delta=v[:,0]-v[:,1]
        with np.errstate(invalid='ignore',divide='ignore'):
            interact=(left@delta)/left.sum(axis=1)-(right@delta)/right.sum(axis=1)
        return np.c_[means[:,0]-means[:,1],interact,((weight@crawl_delta)*seeds).sum(axis=1)/den,
                     means[:,0]-means[:,2],means[:,3]-means[:,2],means[:,3]-means[:,4],
                     means[:,3]-means[:,1]]
    w=sc.w*sc.ok
    point=compute(w[None,:],np.full((1,ns),1/ns))[0]
    draws=[]
    for start in range(0,INF['bootstrap_draws'],64):
        k=min(64,INF['bootstrap_draws']-start)
        weights=np.zeros((k,n))
        seeds=np.zeros((k,ns))
        for j in range(k):
            for g in groups:
                weights[j,g]=np.bincount(rng.integers(len(g),size=len(g)),minlength=len(g))
            seeds[j]=np.bincount(rng.integers(ns,size=ns),minlength=ns)/ns
        draws.append(compute(weights*w,seeds))
    boot=np.concatenate(draws)
    names=INF['contrasts']+['count_ppr-count_pop','count_position-count_pop',
                            'count_position-count_shuffled','count_position-count']
    rows=[]
    for i,key in enumerate(names):
        valid=boot[:,i][np.isfinite(boot[:,i])]
        tail=INF['family_alpha']/6
        lo,hi,adjlo,adjhi=np.quantile(valid,[.025,.975,tail,1-tail])
        primary=i<3 and month==CFG['primary']
        rows.append(dict(month=month,contrast=key,delta=point[i],lower95=lo,upper95=hi,
                         lower_family=adjlo if primary else None,upper_family=adjhi if primary else None,
                         invalid=len(boot)-len(valid)))
    return rows


def analyze(p,counts,month,results):
    timer=clock()
    obs,audit=labels(month,p['src'])
    sc=Scoring(p,obs,counts)
    scores={}
    full={}
    strata=p['stratum']
    everywhere=np.ones(sc.n,bool)
    for model in MODEL_KEYS:
        metric=sc.score(ranking(p,p[model])[sc.indices])
        scores[model]=metric['ndcg']
        if model=='count':
            full=metric
        for subset in ['all',*LEVELS,'sparse','rich']:
            if subset=='all':
                mask=everywhere
            elif subset in LEVELS:
                mask=strata==subset
            else:
                mask=np.isin(strata,LEVELS[:2] if subset=='sparse' else LEVELS[2:])
            results['ranking'].append(dict(month=month,scope=subset,model=model,**sc.summary(metric,everywhere,mask)))
    print(month, 'observed',sc.ok.sum(),'full Count',weighted(scores['count'],sc.w*sc.ok),flush=True)
    deltas=[]
    reference=weighted(scores['count'],sc.w*sc.ok)
    for i,(policy,seed) in enumerate(itertools.product(PLAN['policies'],PLAN['seeds'])):
        first=p['stages'][i]
        src=first[:sc.n]
        dst=first[sc.n:]
        for j,budget in enumerate(PLAN['budgets']):
            fetched=src<=j
            mask=(dst<=j)&fetched[p['group']]
            closed=sc.score(ranking(p,p['count'],mask)[sc.indices])
            served=np.logical_or.reduceat(mask,p['ptr'][:-1])
            opened=gate(full,fetched)
            for mode,metrics,service in [('open',opened,fetched),('closed',closed,served)]:
                summary=sc.summary(metrics,service)
                results['crawl'].append(dict(month=month,policy=policy,seed=seed,budget=budget,mode=mode,
                    fetched=weighted(fetched,sc.w),fetched_observed=weighted(fetched,sc.w*sc.ok),
                    relative=summary['ndcg']/reference,**summary))
            lost=full['ndcg']-opened['ndcg']
            gain=opened['ndcg']-closed['ndcg']
            check(np.allclose(full['ndcg']-closed['ndcg'],lost+gain,atol=1e-12,rtol=0),
                  'Inconsistent decomposition')
            if policy==PLAN['primary_policy'] and budget==PLAN['primary_budget']:
                deltas.append(gain)
                idx=PLAN['seeds'].index(seed)
                row=p['masked'][idx]
                inverted=np.zeros(len(p['dst'])+1,dtype=np.int32)
                inverted[row.ravel()]=np.tile(np.arange(1,row.shape[1]+1),sc.n)
                part=sc.score(inverted[sc.indices],fetched[sc.g])
                ww=sc.w*sc.ok*fetched
                results['mechanism'].append(dict(month=month,seed=seed,
                    observed_fetched=int((sc.ok&fetched).sum()),source_loss=weighted(lost,sc.w*sc.ok),
                    recovery=weighted(gain,sc.w*sc.ok),wins=int((gain>1e-12).sum()),
                    losses=int((gain< -1e-12).sum()),ppr_available=weighted(part['ndcg'],ww),
                    ppr_full=weighted(scores['count_ppr'],ww),ppr_gain=weighted(scores['count_ppr']-part['ndcg'],ww)))
    delta=np.stack(deltas,axis=1)
    results['contrasts'].extend(contrasts(p,sc,scores,delta,month))
    np.savez_compressed(WORK/f'scores-{month}.npz',src=p['src'],observed=sc.ok,weight=sc.w,
                        label_mass=sc.mass,label_pairs=sc.pairs,bfs_delta=delta,**scores)
    audit.update(month=month,cost=elapsed(timer))
    results['audits'].append(audit)
    return sc.ok


def curve(records):
    groups={}
    for r in records:
        key=(r['month'],r['policy'],r['budget'],r['mode'])
        groups.setdefault(key,[]).append(r)
    rows=[]
    for (month,policy,budget,mode),group in groups.items():
        avg={k:np.mean([row[k] for row in group]) for k in group[0]
             if k not in ('month','seed','policy','budget','mode')}
        v=[r['ndcg'] for r in group]
        rows.append(dict(month=month,policy=policy,budget=budget,mode=mode,
                         min_seed=min(v),max_seed=max(v),**avg))
    return rows


def main():
    seal=verify_seal()
    start=clock()
    before=datetime.now(timezone.utc).isoformat()
    check(before>seal['timestamp'],'Clock order')
    p=load()
    counts=lookup(None,p['src'])
    result={k:[] for k in ['ranking','crawl','mechanism','contrasts','audits']}
    seen={}
    for month in [CFG['primary'],CFG['replication'],*CFG['horizons']]:
        seen[month]=analyze(p,counts,month,result)
        for name,rows in result.items():
            if name!='audits':
                table(REPORT/(name+'.csv'),rows)
        table(REPORT/'curves.csv',curve(result['crawl']))
        print(month,result['contrasts'][-7]['delta'],result['contrasts'][-6]['delta'],
              result['contrasts'][-5]['delta'],flush=True)
    table(REPORT/'overlap.csv',[dict(month_a=a,month_b=b,both=int((seen[a]&seen[b]).sum()),
        either=int((seen[a]|seen[b]).sum())) for a,b in itertools.combinations(seen,2)])
    record=dict(started=before,finished=datetime.now(timezone.utc).isoformat(),cost=elapsed(start),
                freeze_sha256=file_digest(WORK/'freeze.json'),evaluator_sha256=file_digest(Path(__file__)), all_months=int(np.logical_and.reduce(list(seen.values())).sum()),
                audits=result['audits'],scores={f.name:file_digest(f) for f in sorted(WORK.glob('scores-*.npz'))},
                tables={name:file_digest(REPORT/(name+'.csv')) for name in
                        ('ranking','contrasts','crawl','curves','mechanism','overlap')})
    (REPORT/'evaluation.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    main()
