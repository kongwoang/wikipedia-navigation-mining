"""June-only selection and sealing of additional course rankings. No test labels."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .course_walks import CFG, CONFIG, E, OUT, REPORT
from .evaluation import evaluate_source
from .full_crawl import ROOT, WORK, check, clock, elapsed, table
from .full_evaluate import load
from .full_predict import (diagnostics, features, labels, load_graph, lookup, local, order,
                           prior, source_list, verify_seal)
from .utils import file_digest, write_json


def backoff(counts, popularity, mass, mix):
    global_prior = (popularity + 1.) / (popularity + 1.).sum()
    total = counts.sum()
    if total + mass == 0:
        return global_prior
    q = (1. - mix) / len(counts) + mix * global_prior
    return (counts + mass*q) / (total + mass)


def select(g):
    src, w, _ = source_list('dev')
    obs, _ = labels('2026-06', src)
    counts = lookup(g, src)
    diag = diagnostics()
    dev = []
    for u, idx, wt in zip(src, np.searchsorted(g['ids'], src), w):
        if u in obs:
            name, dest, f, _, _ = features(g, int(idx), counts, diag)
            dev.append((name, dest, f, wt, obs[u]))
    trials = []

    def score(make):
        values = []
        for name, dest, f, wt, truth in dev:
            pred = order(name, dest, make(f))[:20]
            values.append(evaluate_source(name, dest, pred, truth).all_metrics['ndcg@10'])
        return float(np.average(values, weights=[r[3] for r in dev]))

    for mass in CFG['markov_mass']:
        for mix in CFG['markov_mix']:
            value = score(lambda f: backoff(f['count'], f['popularity'], mass, mix))
            trials.append(dict(model='markov', mass=mass, mix=mix, weight='', ndcg=value))
    best = max(t['ndcg'] for t in trials)
    choice = next(t for t in trials if t['ndcg'] >= best-1e-12)
    mass, mix = choice['mass'], choice['mix']
    for weight in CFG['fusion_weight']:
        value = score(lambda f: weight*backoff(f['count'], f['popularity'], mass, mix)
                      + (1-weight)*f['ppr_local'])
        trials.append(dict(model='fusion', mass=mass, mix=mix, weight=weight, ndcg=value))
    best = max(t['ndcg'] for t in trials if t['model']=='fusion')
    chosen = next(t for t in reversed(trials) if t['model']=='fusion' and t['ndcg'] >= best-1e-12)
    table(REPORT / 'validation.csv', trials)
    return dict(chosen, sources=len(dev))


def prepare():
    verify_seal()
    check(not (OUT / 'seal.json').exists(), 'Already sealed')
    OUT.mkdir(exist_ok=True, parents=True)
    REPORT.mkdir(exist_ok=True, parents=True)
    start = clock()
    g = load_graph()
    choice = select(g)
    print('Chosen on June', choice, flush=True)
    p = load()
    q = np.empty(len(p['dst']))
    diag = diagnostics()
    for i, u in enumerate(np.searchsorted(g['ids'], p['src'])):
        dest, a = local(g, int(u))
        sl = slice(*p['ptr'][i:i+2])
        check(np.array_equal(g['ids'][dest], p['dst'][sl]), 'Changed graph')
        q[sl] = prior(a, diag)
    path = OUT / 'local.npy'
    np.save(path, q)
    (OUT / 'local.json').write_text(json.dumps(dict(choice=choice, ppr=diag, sha256=file_digest(path),
        **elapsed(start)), indent=2) + '\n')


def seal_inputs():
    files = [CONFIG, WORK / 'freeze.json', REPORT / 'validation.csv',
             REPORT / 'cost.json', OUT / 'orders.npz', ROOT / 'docs/VIWIKI_COURSE_V2.md']
    files += [Path(__file__).with_name(f'{name}.py') for name in (
        'course_predict', 'course_graph', 'course_walks', 'course_evaluate', 'embeddings', 'full_evaluate')]
    return {str(f.relative_to(ROOT)): file_digest(f) for f in files}


def verify():
    verify_seal()
    seal = json.loads((OUT / 'seal.json').read_text())
    check(seal == json.loads((REPORT / 'seal.json').read_text()), 'Seal differs')
    check(seal['sha256'] == seal_inputs(), 'Changed study artifacts')
    return seal


def seal():
    verify_seal()
    check(not (OUT / 'seal.json').exists(), 'Already sealed')
    start = clock()
    p = load()
    g = load_graph()
    costs = {}

    def read(name, suffix='.npy'):
        path = OUT / (name + suffix)
        costs[name] = json.loads((OUT / (name + '.json')).read_text())
        check(file_digest(path) == costs[name]['sha256'], f'Bad intermediate {name}')
        return np.load(path, allow_pickle=False)

    with read('graph', '.npz') as graph:
        scores = dict(graph)
    for variant in ('static', 'weighted'):
        members = []
        for seed in E['seeds']:
            member = read(f'{variant}-{seed}').astype(float)
            scores[f'n2v_{variant}_{seed}'] = member
            members.append(member)
        scores[f'n2v_{variant}'] = np.mean(members, axis=0)
    q = read('local')
    choice = costs['local']['choice']
    pop = g['pop'][np.searchsorted(g['ids'], p['dst'])]
    orders = {name: np.empty(len(q), np.int32) for name in [
        *scores, 'markov', 'fusion', 'combsum', 'borda', 'reciprocal']}
    for i, u in enumerate(p['src']):
        lo, hi = p['ptr'][i:i+2]
        sl = slice(lo, hi)
        names = list(map(str, p['dst'][sl]))
        slot = {name: lo+j for j, name in enumerate(names)}
        def perm(x):
            return np.array([slot[t] for t in order(str(u), names, x)])
        local_order = p['ppr_local'][sl]
        check(np.array_equal(perm(q[sl]), local_order), 'PPR differs from vi-full-v1')
        m = backoff(p['train'][sl], pop[sl], choice['mass'], choice['mix'])
        w = choice['weight']
        orders['markov'][sl] = perm(m)
        orders['fusion'][sl] = perm(w*m + (1-w)*q[sl])
        orders['combsum'][sl] = perm(m + q[sl])
        r1 = np.argsort(orders['markov'][sl])+1
        r2 = np.argsort(local_order)+1
        orders['borda'][sl] = perm(-(r1+r2))
        orders['reciprocal'][sl] = perm(1/r1 + 1/r2)
        for name, values in scores.items():
            orders[name][sl] = perm(values[sl])
    np.savez_compressed(OUT / 'orders.npz', **orders)
    costs['combine'] = elapsed(start)
    (REPORT / 'cost.json').write_text(json.dumps(costs, indent=2) + '\n')
    record = dict(models=list(orders), sha256=seal_inputs(), timestamp=datetime.now(timezone.utc).isoformat())
    write_json(OUT / 'seal.json', record)
    (REPORT / 'seal.json').write_bytes((OUT / 'seal.json').read_bytes())
    print('Sealed', verify()['timestamp'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=['prepare','seal'])
    if parser.parse_args().step == 'prepare':
        prepare()
    else:
        seal()
