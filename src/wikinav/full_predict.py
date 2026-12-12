"""Compute v1 rankings using the June development panel only. Seal before evaluation."""
import csv
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import csr_matrix

from .evaluation import evaluate_source
from .full_crawl import CFG, PLAN, WORK, REPORT, PANEL, ROOT, TRAIN, check, table, clock, elapsed, verify_design
from .ranking import rank_candidates
from .sparse_models import normalize, solve_ppr
from .study_data import click_table
from .utils import file_digest, digest, write_json
from .vi_study import PREPARED, RAW, CATALOG, verify_file

R = CFG['ranking']
PRIORS = ['count_pop','count_ppr','count_position']
BASE = Path(__file__).parent


def source_list(split):
    with (PANEL/'sources.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['split']==split]
    return np.array([int(r['page_id']) for r in rows]), np.array(
        [int(r['population'])/int(r['sample_size']) for r in rows]), np.array([r['stratum'] for r in rows])


def labels(month, sources):
    if month!=CFG['validation']:
        check((WORK/'freeze.json').exists(),'Predictions not sealed')
    else:
        check(np.array_equal(sources, source_list('dev')[0]),'June requires dev only')
    path=RAW/f'clickstream-viwiki-{month}.tsv.gz'
    verify_file(path,json.loads(CATALOG.read_text())[path.name])
    with duckdb.connect(str(PREPARED/'study.duckdb'), read_only=True) as db:
        db.execute("SET threads=4")
        audit=click_table(db,path,10,'quarantine')
        rows=db.execute("""SELECT source,coalesce(target::VARCHAR,concat('oov:',curr)) AS target_label,sum(n)
            FROM matched WHERE type='link' AND source IN (SELECT unnest(?))
            AND (target IS NULL OR source!=target) GROUP BY source,target_label ORDER BY source,target_label""",
            [sources.tolist()]).fetchall()
    obs=defaultdict(dict)
    for src,target,n in rows:
        obs[int(src)][target]=int(n)
    audit.update(sha256=file_digest(path),panel_sources=len(obs),panel_pairs=len(rows),
                 panel_clicks=sum(r[2] for r in rows),oov_pairs=sum(t.startswith('oov:') for _,t,_ in rows),
                 oov_clicks=sum(n for _,t,n in rows if t.startswith('oov:')))
    return obs,audit


def load_graph():
    return {k:np.load(WORK/f'{k}.npy',mmap_mode='r') for k in ('ptr','edges','ids','sizes','pop')}


def lookup(g,sources):
    with duckdb.connect() as db:
        return {(s,t):n for s,t,n in db.execute("""SELECT s,t,sum(n) FROM read_parquet(?)
            WHERE s IN (SELECT unnest(?)) GROUP BY s,t""",[str(TRAIN),sources.tolist()]).fetchall()}


def local(g,src):
    """Build induced binary CSR from the neighbors of one source; keep wikitext order."""
    ptr,edges=g['ptr'],g['edges']
    targets=edges[ptr[src]:ptr[src+1]]
    vertices=[src,*targets.tolist()]
    index={v:i for i,v in enumerate(vertices)}
    indices=[]
    starts=[0]
    array=memoryview(edges)
    for u in vertices:
        indices.extend(index[v] for v in array[ptr[u]:ptr[u+1]] if v in index)
        starts.append(len(indices))
    size=len(vertices)
    mat=csr_matrix((np.ones(len(indices)),indices,starts),shape=(size,size))
    return targets, normalize(mat)


def prior(mat,diag):
    scores,d=solve_ppr(mat,0,damping=R['ppr_continue'],tolerance=R['ppr_tolerance'],max_iterations=R['ppr_max_iter'])
    check(d['residual']<=R['ppr_tolerance'] and scores[1:].min()>0,'PPR failure')
    diag['solves']+=1
    diag['residual']=max(diag['residual'],d['residual'])
    diag['iterations']=max(diag['iterations'],d['iterations'])
    return np.round(scores[1:]/scores[1:].sum(),R['ppr_round'])


def features(g,src,counts,diag):
    targets,mat=local(g,src)
    source=str(g['ids'][src])
    ids=g['ids'][targets].tolist()
    names=list(map(str,ids))
    n=np.array([counts.get((int(source),t),0) for t in ids],dtype=np.float64)
    pos=1/np.arange(1,len(ids)+1)
    pop=g['pop'][targets].astype(float)
    q=prior(mat,diag)
    shuffled=sorted(range(len(ids)),key=lambda i:(digest(['position-control',R['tie_seed'],source,names[i]]),names[i]))
    pos=pos/math.fsum(pos)
    shuffled_pos=np.empty_like(pos)
    shuffled_pos[shuffled]=pos
    feat=dict(count=n,uniform=n*0,popularity=pop,ppr_local=q,count_position=pos,count_ppr=q,
              count_pop=(pop+1)/math.fsum(pop+1),count_shuffled=shuffled_pos)
    return source,names,feat,targets,mat


def order(src,names,values):
    return rank_candidates(src,names,dict(zip(names,values)),k=len(names),seed=R['tie_seed'])


def diagnostics():
    return dict(residual=0.,iterations=0,solves=0)


def choose(g):
    start=clock()
    sources,w,_=source_list('dev')
    dev,audit=labels(CFG['validation'],sources)
    counts=lookup(g,sources)
    grid={(model,tau):[] for model in PRIORS for tau in R['prior_mass']}
    diag=diagnostics()
    for u,idx,weight in zip(sources,np.searchsorted(g['ids'],sources),w):
        if u not in dev:
            continue
        src,names,feat,_,_=features(g,int(idx),counts,diag)
        for (model,tau),vals in grid.items():
            ranks=order(src,names,feat['count']+tau*feat[model])
            value=evaluate_source(src,names,ranks[:20],dev[u]).all_metrics['ndcg@10']
            vals.append((value,weight))
    trials=[]
    selected={}
    for model in PRIORS:
        means={}
        for tau in R['prior_mass']:
            v,w=zip(*grid[model,tau])
            means[tau]=np.average(v,weights=w)
            trials.append(dict(model=model,tau=tau,sources=len(v),ndcg10=means[tau]))
        selected[model]=min(t for t in means if max(means.values())-means[t]<=1e-12)
    selected['count_shuffled']=selected['count_position']
    table(REPORT/'validation.csv',trials)
    result=dict(chosen=selected,dev_audit=audit,ppr=diag,cost=elapsed(start))
    (REPORT/'selection.json').write_text(json.dumps(result,indent=2)+'\n')
    print("June development:",selected,len(dev),flush=True)
    return selected


def visits(g,nodes,policy,seed):
    load=np.full(len(g['ids']),PLAN['reference']+1,dtype=np.int32)
    order_array=np.load(WORK/f'order-{policy}-{seed}.npy')
    load[order_array]=np.arange(1,len(order_array)+1)
    return load[nodes]


def predict(g,selected):
    start=clock()
    sources,w,stratum=source_list('evaluation')
    source_idx=np.searchsorted(g['ids'],sources)
    counts=lookup(g,sources)
    bfs=[visits(g,slice(None),PLAN['primary_policy'],s)<=PLAN['primary_budget'] for s in PLAN['seeds']]
    more=[np.zeros(len(g['ids']),bool) for _ in bfs]
    ptr=np.r_[0,np.cumsum(np.diff(g['ptr'])[source_idx])]
    size=ptr[-1]
    dst=np.empty(size,dtype=np.int32)
    train=np.empty(size,dtype=np.int64)
    perms={m:np.empty(size,dtype=np.int32) for m in R['models']}
    masked=np.full((len(bfs),len(sources),R['cutoff']),size,dtype=np.int32)
    diag=diagnostics()
    partial=diagnostics()
    partial_s=0.
    for i,idx in enumerate(source_idx):
        src,names,f,targets,mat=features(g,int(idx),counts,diag)
        slots=slice(ptr[i],ptr[i+1])
        loc={name:j+ptr[i] for j,name in enumerate(names)}
        dst[slots]=targets
        train[slots]=f['count']
        for model,permutation in perms.items():
            values=f['count']+selected[model]*f[model] if model in selected else f[model]
            permutation[slots]=[loc[v] for v in order(src,names,values)]
        before=time.monotonic()
        cache={}
        for k,view in enumerate(bfs):
            if not view[idx]:
                continue
            more[k][targets]=True
            available=view[targets]
            key=available.tobytes()
            if key not in cache:
                if available.all():
                    ranks=perms['count_ppr'][slots][:20]
                else:
                    incomplete=mat.multiply(np.r_[True,available][:,None]).tocsr()
                    incomplete.eliminate_zeros()
                    scores=f['count']+selected['count_ppr']*prior(incomplete,partial)
                    ranks=[loc[v] for v in order(src,names,scores)[:20]]
                cache[key]=ranks
            ranks=cache[key]
            masked[k,i,:len(ranks)]=ranks
        partial_s+=time.monotonic()-before
        if (i+1)%3000==0:
            print("Scored",i+1,flush=True)
    check(np.array_equal(np.sort(perms['count']),np.arange(size)),'Bad candidate order')
    table(REPORT/'neighborhood_cost.csv',[
        dict(seed=seed,sources=int(view[source_idx].sum()),extra_pages=int((added&~view).sum()),
             extra_bytes=int(g['sizes'][added&~view].sum()))
        for seed,added,view in zip(PLAN['seeds'],more,bfs)])
    # For each checkpoint the closed ranking is the count permutation filtered by
    # the first budget that contains BOTH endpoints. This encodes all 280 rankings losslessly.
    row=np.repeat(np.arange(len(sources)),np.diff(ptr))
    stages=[]
    for policy in PLAN['policies']:
        for seed in PLAN['seeds']:
            fetch=visits(g,np.r_[source_idx,dst],policy,seed)
            stages.append(np.searchsorted(PLAN['budgets'],fetch).astype('uint8'))
    np.savez_compressed(WORK/'predictions.npz',src=sources,weight=w,stratum=stratum,
                        dst=g['ids'][dst],ptr=ptr,train=train,masked=masked,stages=np.stack(stages),**perms)
    cost=elapsed(start)
    cost.update(seconds_per_source=cost['wall_s']/len(sources),partial_wall_s=partial_s)
    return dict(sources=len(sources),candidates=int(size),ppr=diag,partial=partial,cost=cost)


def seal_files():
    files=[PANEL/'manifest.json',PANEL/'sources.csv',PANEL/'starts.csv',TRAIN,GRAPH_PATH,
           ROOT/'configs/vi-full-v1.toml',ROOT/'docs/VIWIKI_FULL_PROTOCOL.md',
           WORK/'predictions.npz',REPORT/'selection.json',REPORT/'validation.csv',REPORT/'traversal.csv']
    files+=sorted(WORK.glob('*.npy'))
    files+=[BASE/f'{k}.py' for k in ('full_predict','full_crawl','evaluation','study_data','ranking','sparse_models','utils')]
    return {str(p.relative_to(ROOT)):file_digest(p) for p in files}


GRAPH_PATH=ROOT/'data/processed/viwiki-full-20260501/manifest.json'


def verify_seal():
    verify_design()
    freeze=json.loads((WORK/'freeze.json').read_text())
    check(freeze['sha256']==seal_files(),'Seal mismatch')
    check((WORK/'freeze.json').read_bytes()==(REPORT/'freeze.json').read_bytes(),'Report mismatch')
    return freeze


def main():
    if (WORK/'freeze.json').exists():
        print('Verified',verify_seal()['timestamp'])
        return
    verify_design()
    g=load_graph()
    selected=choose(g)
    result=predict(g,selected)
    result.update(sha256=seal_files(),timestamp=datetime.now(timezone.utc).isoformat())
    write_json(WORK/'freeze.json',result)
    write_json(REPORT/'freeze.json',result)
    print('Sealed',verify_seal()['timestamp'],flush=True)


if __name__=='__main__':
    main()
