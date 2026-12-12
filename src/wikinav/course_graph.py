"""Authority, prestige, and bounded cycles on the frozen viwiki snapshot."""
import json
import math

import numpy as np

from .course_walks import CFG, OUT, adjacency
from .full_crawl import WORK, clock, elapsed, check
from .full_predict import load_graph, verify_seal
from .utils import file_digest


def prestige(a, damping=0.85, tol=1e-11):
    n = a.shape[0]
    degree = np.diff(a.indptr)
    nonzero = np.maximum(1, degree)
    dangling = degree == 0
    at = a.T.tocsr()
    rank = np.full(n, 1. / n)
    for it in range(1, 501):
        nxt = damping * (at @ (rank / nonzero)) + (1 - damping + damping*rank[dangling].sum()) / n
        change = np.linalg.norm(nxt - rank, ord=1)
        if change < tol:
            check(np.isclose(nxt.sum(), 1.) and nxt.min() > 0, 'Invalid PageRank mass')
            return nxt, it, float(change)
        rank = nxt
    raise ArithmeticError('PageRank failed to converge')


def authorities(multiply, n, tol=1e-9, limit=2000):
    """One HITS iteration computes hubs then authorities with a single normalization."""
    state = np.full(n, 1. / math.sqrt(n))
    for it in range(1, limit+1):
        nxt = multiply(state)
        norm = np.linalg.norm(nxt)
        if norm == 0:
            return np.zeros(n), it, 0.
        nxt /= norm
        change = np.linalg.norm(nxt - state)
        if change < tol:
            return nxt, it, float(change)
        state = nxt
    raise ArithmeticError(f'HITS failed after {limit} steps on {n} nodes, change={change}')


def neighbors(a, u):
    return a.indices[a.indptr[u]:a.indptr[u+1]]


def local_scores(a, incoming, u, dest, index):
    """Root {u}; include all incoming and outgoing nodes and retain every internal edge."""
    parents = neighbors(incoming, u)
    base = np.unique(np.r_[u, parents, dest])
    n = len(base)
    index[base] = np.arange(n)
    rows = a[base].tocoo()
    mapped = index[rows.col]
    keep = mapped >= 0
    left, right = rows.row[keep], mapped[keep]

    def step(x):
        hubs = np.bincount(left, weights=x[right], minlength=n)
        return np.bincount(right, weights=hubs[left], minlength=n)

    scores, it, change = authorities(step, n, CFG['hits_tolerance'], CFG['hits_limit'])
    # Every u->v->w->u triangle is inside this very same base.
    out = index[dest]
    direct = np.zeros(n, dtype=bool)
    back = np.zeros(n, dtype=bool)
    direct[out] = True
    back[index[parents]] = True
    tri = direct[left] & back[right]
    triangles = np.bincount(left[tri], minlength=n) + np.bincount(right[tri], minlength=n)
    cycles = math.exp(-2) * back[out] + math.exp(-3) * triangles[out]
    index[base] = -1
    return scores[out], cycles, (n, it, change, back[out].sum(), tri.sum())


def main():
    verify_seal()
    OUT.mkdir(parents=True, exist_ok=True)
    check(not (OUT / 'seal.json').exists(), 'Predictions already sealed')
    start = clock()
    g = load_graph()
    with np.load(WORK / 'predictions.npz') as z:
        src = np.searchsorted(g['ids'], z['src'])
        dest = np.searchsorted(g['ids'], z['dst'])
        ptr = z['ptr']
    a = adjacency(g)
    at = a.T.tocsr()
    stats = {'setup': elapsed(start)}
    start = clock()
    pr, it, change = prestige(a, CFG['pagerank_damping'])
    stats['pagerank'] = dict(iterations=it, change=change, **elapsed(start))
    start = clock()
    fixed, it, change = authorities(lambda x: at @ (a @ x), len(pr),
                                    CFG['hits_tolerance'], CFG['hits_limit'])
    stats['hits_global'] = dict(iterations=it, change=change, **elapsed(start))
    start = clock()
    hits = np.empty(len(dest))
    cycles = np.empty_like(hits)
    index = np.full(len(pr), -1, np.int32)
    log = []
    for i, u in enumerate(src):
        sl = slice(ptr[i], ptr[i+1])
        check(np.array_equal(neighbors(a, u), np.sort(dest[sl])), 'Candidate mismatch')
        hits[sl], cycles[sl], record = local_scores(a, at, u, dest[sl], index)
        log.append(record)
        if (i+1) % 5000 == 0:
            print('Processed', i+1, flush=True)
    sizes, iterations, residuals, pairs, triples = np.asarray(log).T
    stats['hits_root_and_cycles'] = dict(max_nodes=int(sizes.max()), median_nodes=float(np.median(sizes)),
        max_iterations=int(iterations.max()), max_change=float(residuals.max()),
        rooted_pairs=int(pairs.sum()), rooted_triangles=int(triples.sum()), **elapsed(start))
    path = OUT / 'graph.npz'
    np.savez_compressed(path, indegree=np.diff(at.indptr)[dest], pagerank=pr[dest],
                        hits_global=fixed[dest].round(9), hits_root=hits.round(9), cycle3=cycles)
    stats['sha256'] = file_digest(path)
    (OUT / 'graph.json').write_text(json.dumps(stats, indent=2) + '\n')
    print(stats)


if __name__ == '__main__':
    main()
