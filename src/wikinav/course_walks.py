"""One directed node2vec walk per article with batched second-order sampling."""
import argparse
import json
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import csr_matrix

from .full_crawl import ROOT, TRAIN, WORK, clock, elapsed, check
from .full_predict import load_graph, verify_seal
from .utils import file_digest

CONFIG = ROOT / 'configs/vi-course-v2.toml'
CFG = tomllib.loads(CONFIG.read_text())
OUT = ROOT / 'results' / CFG['study']
REPORT = ROOT / 'reports/viwiki-2026/course-v2'
E = CFG['embedding']


def adjacency(g):
    n = len(g['ids'])
    a = csr_matrix((np.ones(len(g['edges']), dtype=np.uint8), g['edges'], g['ptr']),
                   shape=(n, n), copy=True)
    a.sort_indices()
    check(a.has_canonical_format, 'Duplicate links')
    return a


def weighted_cdf(g, a, mass):
    """CDF per row for counts on existing links plus mass / outdegree."""
    with duckdb.connect() as db:
        s, t, n = db.execute('SELECT s,t,sum(n)::BIGINT FROM read_parquet(?) GROUP BY s,t',
                             [str(TRAIN)]).fetchnumpy().values()
    u, v = np.searchsorted(g['ids'], s), np.searchsorted(g['ids'], t)
    check(np.array_equal(g['ids'][u], s) and np.array_equal(g['ids'][v], t), 'Train IDs')
    counts = csr_matrix((n, (u,v)), shape=a.shape)
    weight = counts.multiply(a).tocsr()
    check(int(weight.sum()) == 13930406, 'Linked training mass')
    degree = np.diff(a.indptr)
    row = np.repeat(np.arange(len(degree), dtype=np.int32), degree)
    w = (weight + a.multiply((mass / np.maximum(degree, 1))[:, None])).tocsr()
    w.sort_indices()
    check(np.array_equal(a.indices, w.indices) and np.array_equal(a.indptr, w.indptr), 'Support')
    # Encoding row number + cumulative probability permits one vectorized search.
    totals = np.asarray(w.sum(axis=1)).ravel()
    cum = np.cumsum(w.data / totals[row])
    offsets = np.r_[0., cum][a.indptr[:-1]]
    cum -= offsets[row]
    cum += row
    active = np.flatnonzero(degree)
    cum[a.indptr[active + 1] - 1] = active + 1.
    check(np.all(np.diff(cum) > 0), 'CDF must increase')
    return cum


def draw(a, current, previous, rng, p, q, cdf=None):
    """Propose a directed neighbor and accept with bias / max_bias."""
    if p <= 0 or q <= 0:
        raise ValueError('Walk bias must be positive')
    result = np.empty(len(current), dtype=np.int32)
    pending = np.arange(len(current))
    bound = max(1 / p, 1., 1 / q)
    while pending.size:
        u = current[pending]
        r = rng.random(len(u))
        if cdf is None:
            begin = a.indptr[u]
            j = begin + (r * (a.indptr[u + 1] - begin)).astype(np.int32)
        else:
            j = np.searchsorted(cdf, u.astype(float) + r, side='right')
            j = np.minimum(j, a.indptr[u+1] - 1)
        check(np.all((j >= a.indptr[u]) & (j < a.indptr[u+1])), 'Invalid proposal')
        v = a.indices[j]
        result[pending] = v
        if previous is None or p == q == 1:
            break
        t = previous[pending]
        # Same directed convention as embeddings.DirectedWalks.
        near = np.asarray(a[v, t]).ravel() != 0
        bias = np.where(v == t, 1 / p, np.where(near, 1., 1 / q))
        pending = pending[rng.random(len(v)) * bound >= bias]
    return result


def walks(a, seed, length, p, q, cdf=None):
    rng = np.random.default_rng(seed)
    paths = np.full((a.shape[0], length), -1, dtype=np.int32)
    paths[:, 0] = rng.permutation(a.shape[0])
    live = np.arange(a.shape[0])
    degree = np.diff(a.indptr)
    for step in range(1, length):
        live = live[degree[paths[live, step-1]] > 0]
        if not live.size:
            break
        prev = paths[live, step-2] if step > 1 else None
        paths[live, step] = draw(a, paths[live, step-1], prev, rng, p, q, cdf)
    return paths


def train(job):
    from gensim.models import Word2Vec
    from gensim.models.word2vec_inner import _wikinav_negative_dot_check
    from .embeddings import stable_hash
    check(_wikinav_negative_dot_check() == -1., 'Run scripts/install_gensim_fix.py')
    weighted, seed = job
    name = ('weighted' if weighted else 'static') + f'-{seed}'
    start = clock()
    g = load_graph()
    a = adjacency(g)
    cdf = weighted_cdf(g, a, E['weight_mass']) if weighted else None
    paths = walks(a, seed, E['length'], E['p'], E['q'], cdf)
    tokens = int(np.count_nonzero(paths >= 0))
    walk_cost = elapsed(start)
    print(name, 'tokens', tokens, walk_cost, flush=True)
    del a, cdf
    # Reuse token objects across walks. No resampling between epochs.
    keys = list(map(str, range(len(paths))))
    corpus = [[keys[x] for x in row if x >= 0] for row in paths.tolist()]
    model = Word2Vec(vector_size=E['dimension'], window=E['window'], min_count=1, workers=1,
                     sg=1, negative=E['negative'], hs=0, sample=0, seed=seed,
                     hashfxn=stable_hash, shrink_windows=False, sorted_vocab=1)
    model.build_vocab(corpus)
    check(len(model.wv) == len(paths), 'Incomplete vocabulary')
    model.train(corpus, total_examples=len(corpus), epochs=E['epochs'])
    del corpus
    vectors = model.wv.vectors[np.fromiter((model.wv.key_to_index[k] for k in keys), np.int32)]
    norms = np.linalg.norm(vectors, axis=1)
    check(np.isfinite(norms).all() and norms.min() > 0, 'Invalid embedding')
    vectors /= norms[:, None]
    with np.load(WORK / 'predictions.npz') as saved:
        u = np.searchsorted(g['ids'], saved['src'])
        v = np.searchsorted(g['ids'], saved['dst'])
        row = np.repeat(u, np.diff(saved['ptr']))
    score = np.einsum('ij,ij->i', vectors[row], vectors[v])
    path = OUT / (name + '.npy')
    np.save(path, score)
    record = dict(name=name, tokens=tokens, nodes=len(paths), seed=seed,
                  walk_seconds=walk_cost['wall_s'], sha256=file_digest(path), **elapsed(start))
    (OUT / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
    print(name, record, flush=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--workers', type=int, default=2)
    args = cli.parse_args()
    verify_seal()
    OUT.mkdir(parents=True, exist_ok=True)
    check(not (OUT / 'seal.json').exists(), 'Use a fresh working copy')
    jobs = [(weighted, seed) for seed in E['seeds'] for weighted in (False, True)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(train, jobs))


if __name__ == '__main__':
    main()
