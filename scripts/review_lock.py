"""Freeze rankings on disjoint sources before matching evaluation labels.

Only training counts, topology and static title order enter this step.
"""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path

import duckdb
import numpy as np

from freeze_vi_full import CORE, order as salted_order
from review_rankings import blend
from review_union import CACHE, union_graph
from wikinav.course_graph import neighbors, prestige
from wikinav.course_walks import REPORT, adjacency
from wikinav.full_crawl import CFG, GRAPH, PANEL, ROOT, check
from wikinav.full_predict import load_graph, lookup, order, source_list, verify_seal
from wikinav.utils import file_digest, write_json

LOCK = REPORT / "holdout"
SALT = "it4868e:unseen-source-panel:1"
RULES = ("count", "lowpr", "cycles", "mix", "union", "body_hash", "body_mix")
PLAN = {
    "salt": SALT, "strata": CFG["panels"]["names"], "draw": CFG["panels"]["evaluation"],
    "excluded": "all historical core IDs, original development and evaluation panels",
    "target": "eligible residual sources with at least one published outgoing label",
    "primary_month": "2026-11", "future_month": "2026-12", "metric": "full-IDCG NDCG@10",
    "primary": ["body_mix", "union"], "secondary": [["mix", "cycles"], ["body_hash", "union"]],
    "estimator": "mean over labeled sources weighted by residual population / draw in each stratum",
    "interval": "paired percentile 95%, resample full draw within strata, PCG64 seed 962026, 5000 draws",
    "methods": list(RULES), "cycles_fraction": 0.75, "tie_seed": 2026,
    "body_mix": "count descending, static first, static mix or union cycle score for SQL-only, hash",
}
TRACK = [Path(__file__), ROOT/"scripts/review_edges.py", ROOT/"scripts/review_union.py",
         ROOT/"scripts/review_rankings.py", ROOT/"src/wikinav/course_graph.py",
         ROOT/"src/wikinav/course_walks.py", ROOT/"src/wikinav/full_predict.py",
         ROOT/"src/wikinav/ranking.py", PANEL/"sources.csv", ROOT/"reports/viwiki-2026/full-v1/freeze.json"]


def select():
    with (PANEL / "sources.csv").open() as f:
        old = {int(r["page_id"]) for r in csv.DictReader(f)}
    with CORE.open() as f:
        core = {int(r["id"]) for r in csv.DictReader(f)}
    rows = duckdb.execute("select page_id,train_clicks from read_parquet(?) where out_degree between 5 and 500",
                          [str(GRAPH/"sources.parquet")]).fetchall()
    groups = [[] for _ in PLAN["draw"]]
    for u, n in rows:
        if u not in old and u not in core:
            groups[int(n > 0) + int(n >= 100) + int(n >= 1000)].append(u)
    pop = [len(group) for group in groups]
    check(pop == [305206, 18360, 9504, 1015], "Residual panel")
    selected = [u for group, n in zip(groups, PLAN["draw"], strict=True)
                for u in sorted(group, key=lambda v: salted_order(SALT, v))[:n]]
    check(len(set(selected)) == 21000 and not set(selected) & (old | core), "Overlap")
    return (np.array(selected), np.repeat(np.array(pop) / PLAN["draw"], PLAN["draw"]),
            np.repeat(PLAN["strata"], PLAN["draw"]))


def cycles(a, at, u, dest, loc, back):
    """Score both members of each triangle u -> v -> w -> u when eligible."""
    parents = neighbors(at, u)
    back[parents] = True
    loc[dest] = np.arange(len(dest))
    rows = a[dest].tocoo()
    tri = back[rows.col]
    end = loc[rows.col[tri]]
    triangles = (np.bincount(rows.row[tri], minlength=len(dest)) +
                 np.bincount(end[end >= 0], minlength=len(dest)))
    scores = math.exp(-2)*back[dest] + math.exp(-3)*triangles
    loc[dest] = -1
    back[parents] = False
    return scores


def predict(panel, g, graphs, pr, original):
    src, weight, stratum = panel
    a, at, b, bt = graphs
    loc = np.full(len(pr), -1, np.int32)
    back = np.zeros(len(pr), bool)
    train = lookup(g, src)
    ids = g["ids"]
    out = dict(src=src, weight=weight, stratum=stratum)
    for rule in RULES:
        out[rule] = np.zeros((len(src), 10), np.int32)
    ptr, full = [0], []
    for i, u in enumerate(np.searchsorted(ids, src)):
        s = int(src[i])
        static = g["edges"][g["ptr"][u]:g["ptr"][u+1]]
        union = neighbors(b, u)
        ix = np.searchsorted(union, static)
        check(np.array_equal(union[ix], static), "Missing static target")
        dst = ids[union]
        lookup_id = {v:j for j,v in enumerate(dst.tolist())}
        count = np.array([train.get((s,v),0) for v in lookup_id])
        ranked = order(str(s), list(map(str,lookup_id)), count)
        perm = np.array([lookup_id[int(v)] for v in ranked])
        tie = np.empty(len(perm), dtype=np.int32)
        tie[perm] = np.arange(len(perm))
        extra = np.ones(len(perm), np.int8)
        extra[ix] = 0
        cy = cycles(a,at,u,static,loc,back)
        pos = 1./np.arange(1,len(static)+1)
        mix = blend(cy, pos/pos.sum(), PLAN["cycles_fraction"])
        secondary = cycles(b,bt,u,union,loc,back)
        secondary[ix] = mix
        def body(signal):
            return ix[np.lexsort((tie[ix],-signal,-count[ix]))]
        rules = dict(count=perm[extra[perm]==0], lowpr=body(-pr[static]),
                     cycles=body(cy), mix=body(mix), union=perm,
                     body_hash=np.lexsort((tie,extra,-count)),
                     body_mix=np.lexsort((tie,-secondary,extra,-count)))
        if stratum[i] == "zero":
            check(not count.any(), "Unexpected positive count")
            for x,y in (("body_mix","mix"), ("body_hash","count")):
                check(np.array_equal(rules[x][:len(ix)], rules[y]), "Static prefix lost")
        for rule, idx in rules.items():
            top = dst[idx[:10]]
            out[rule][i,:len(top)] = top
        if original:
            full.append(dst[perm].astype(np.int32))
            ptr.append(ptr[-1]+len(dst))
        if (i+1)%5000 == 0:
            print("Ranked", i+1, flush=True)
    if original:
        out.update(dst=np.concatenate(full), ptr=np.array(ptr))
    return out


def verify():
    record = json.loads((LOCK / "seal.json").read_text())
    check(record["plan"] == PLAN, "Protocol changed")
    for filename, sha in record["sha256"].items():
        check(file_digest(ROOT / filename) == sha, "Locked input changed " + filename)
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["freeze","replay","original","verify"])
    mode = ap.parse_args().mode
    if mode == "verify":
        print(verify()["created_utc"])
        return
    verify_seal()
    original = mode == "original"
    panel = source_list("evaluation") if original else select()
    if mode == "freeze":
        check(not LOCK.exists(), "Holdout exists. Use replay.")
    g = load_graph()
    a, b = adjacency(g), union_graph()
    data = predict(panel,g,(a,a.T.tocsr(),b,b.T.tocsr()),prestige(a)[0],original)
    if original:
        check(len(data["dst"]) == 2372304, "Original union panel changed")
        np.savez(CACHE/"reference.npz", **data)
        return
    path = LOCK / "predictions.npz"
    if mode == "replay":
        verify()
        with np.load(path) as ref:
            for key, arr in data.items():
                check(np.array_equal(arr,ref[key]), "Prediction changed " + key)
        print("Reproduced all frozen rankings")
        return
    LOCK.mkdir()
    np.savez_compressed(path, **data)
    write_json(LOCK / "seal.json", dict(
        created_utc=datetime.now(timezone.utc).isoformat(), plan=PLAN,
        graph=json.loads((CACHE/"union.json").read_text()),
        sha256={str(p.relative_to(ROOT)): file_digest(p) for p in TRACK+[path]}))
    print(verify()["sha256"][str(path.relative_to(ROOT))])


if __name__ == "__main__":
    main()
