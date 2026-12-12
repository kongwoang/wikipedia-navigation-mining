"""Retrain SGNS for post-hoc directed scores, retaining only aggregate metrics."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import numpy as np
from gensim.models import Word2Vec
from gensim.models.word2vec_inner import _wikinav_negative_dot_check

from wikinav.course_walks import E, adjacency, walks, weighted_cdf, REPORT
from wikinav.embeddings import stable_hash
from wikinav.full_crawl import ROOT, check, table
from wikinav.full_evaluate import Scoring, load, ranking, weighted
from wikinav.full_predict import load_graph, labels, lookup, verify_seal

DEST = ROOT/"reports/final_report_original_template/tables/followup"


def run_job(job):
    kind, seed, epochs = job
    check(_wikinav_negative_dot_check() == -1., "Install the checked Gensim build")
    g = load_graph()
    a = adjacency(g)
    cdf = weighted_cdf(g, a, E["weight_mass"]) if kind == "weighted" else None
    paths = walks(a, seed, E["length"], E["p"], E["q"], cdf)
    digest = sha256(paths.tobytes()).hexdigest()
    tokens = int(np.sum(paths >= 0))
    name = f"{kind}-{seed}"
    expected = json.loads((REPORT/"cost.json").read_text())[name]
    check(tokens == expected["tokens"], "Different walk length")
    del a, cdf
    keys = list(map(str, range(len(paths))))
    corpus = [[keys[v] for v in row if v >= 0] for row in paths.tolist()]
    del paths
    model = Word2Vec(vector_size=E["dimension"], window=E["window"], min_count=1,
                     workers=1, sg=1, negative=E["negative"], hs=0, sample=0, seed=seed,
                     hashfxn=stable_hash, shrink_windows=False, sorted_vocab=1)
    model.build_vocab(corpus)
    model.train(corpus, total_examples=len(corpus), epochs=epochs)
    del corpus
    idx = np.fromiter((model.wv.key_to_index[k] for k in keys), np.int32)
    p = load()
    u = np.searchsorted(g["ids"], p["src"])[p["group"]]
    v = np.searchsorted(g["ids"], p["dst"])
    left = model.wv.vectors[idx]
    directed = np.einsum("ij,ij->i", left[u], model.syn1neg[idx[v]])
    left /= np.linalg.norm(left, axis=1, keepdims=True)
    cosine = np.einsum("ij,ij->i", left[u], left[v])
    check(np.isfinite(directed).all() and np.isfinite(cosine).all(), "Nonfinite scores")
    print("Retrained", job, tokens, flush=True)
    audit = dict(kind=kind, seed=seed, epochs=epochs, tokens=tokens, walk_sha256=digest)
    return audit, directed, cosine


def main():
    verify_seal()
    p, g = load(), load_graph()
    tie = ranking(p, p["uniform"])
    counts = lookup(g, p["src"])
    with np.load(REPORT/"orders.npz") as z:
        original = {k: z[k] for k in z.files if k.startswith("n2v_")}
    months = {m:Scoring(p, labels(f"2026-{m:02}",p["src"])[0],counts) for m in range(8,12)}
    rows, checks, paths = [], [], {}
    jobs = [(kind, seed, epochs) for kind, epochs in (("weighted",2),("static",2),("weighted",4))
            for seed in E["seeds"]]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run_job, jobs))
    by_group = {}
    for (kind,seed,epochs), (audit, directed, cosine) in zip(jobs,results,strict=True):
        paths[kind,seed,epochs] = audit["walk_sha256"]
        if epochs == 2:
            perm = np.lexsort((tie,-cosine,p["group"]))
            ref = original[f"n2v_{kind}_{seed}"]
            audit["different_slots"] = int(np.count_nonzero(perm != ref))
            check(audit["different_slots"] == 0, "Cannot reproduce original cosine ranking")
        else:
            audit["different_slots"] = ""
        checks.append(audit)
        for label, score in (("cosine",cosine), ("directed",directed)):
            key = (kind,epochs,label)
            by_group.setdefault(key, []).append(score.astype(float))
    for seed in E["seeds"]:
        check(paths["weighted",seed,2] != paths["static",seed,2], "Identical full walk matrices")
        check(paths["weighted",seed,2] == paths["weighted",seed,4], "Walks changed across epochs")
    for (kind,epochs,label), scores in by_group.items():
        for seed,x in zip([*E["seeds"],"mean"],[*scores,np.mean(scores,axis=0)],strict=True):
            perm = np.lexsort((tie,-x,p["group"]))
            ranks = ranking(p,perm)
            for m,sc in months.items():
                value = sc.score(ranks[sc.indices])["ndcg"]
                rows.append(dict(month=f"2026-{m:02}",kind=kind,epochs=epochs,score=label,seed=seed,
                                 ndcg=weighted(value, sc.w*sc.ok)))
    DEST.mkdir(exist_ok=True)
    table(DEST/"embedding_runs.csv",checks)
    table(DEST/"embeddings.csv",rows)


if __name__ == "__main__":
    main()
