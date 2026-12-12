"""Post-hoc, paired budget sweep on the unchanged verification panel."""
import csv
from concurrent.futures import ProcessPoolExecutor

import duckdb
import numpy as np

from wikinav.full_crawl import PLAN, WORK, TRAIN, ROOT, REPORT, traverse, table, check
from wikinav.full_evaluate import Scoring, DISC, load, ranking, weighted
from wikinav.full_predict import labels, lookup, load_graph, verify_seal

DEST = ROOT / "reports/final_report_original_template/tables/followup"
BUDGETS = sorted(set(PLAN["budgets"] + [42238, 75000] + list(range(125000, 500000, 25000))))
POLICIES = PLAN["policies"] + ["direct_out"]
MONTHS = [f"2026-{m:02}" for m in range(7, 12)]


def one_seed(seed):
    g, p = load_graph(), load()
    ptr, pop, edges = g["ptr"].tolist(), g["pop"].tolist(), memoryview(g["edges"])
    with duckdb.connect() as db:
        s, volume = db.execute("SELECT s,sum(n)::BIGINT FROM read_parquet(?) GROUP BY s",
                               [str(TRAIN)]).fetchnumpy().values()
    outgoing = np.zeros(len(pop), dtype=np.int64)
    idx = np.searchsorted(g["ids"], s)
    check(np.array_equal(g["ids"][idx], s) and len(s) == 42238, "Training sources")
    outgoing[idx] = volume
    cat = np.load(WORK/f"catalog-{seed}.npy")
    panel = np.searchsorted(g["ids"], np.r_[p["src"], p["dst"]])
    rows = []
    for policy in POLICIES:
        if policy == "direct_out":
            # Stable sort retains the common seeded catalog order for ties and zero-fill.
            order = cat[np.argsort(-outgoing[cat], kind="stable")[:max(BUDGETS)]]
            restarts = {b: None for b in BUDGETS}
        else:
            order, log = traverse(policy, seed, cat.tolist(), ptr, edges, pop, PLAN["starts"], BUDGETS)
            restarts = {r["budget"]: r["restarts"] for r in log}
            stored = WORK/f"order-{policy}-{seed}.npy"
            if stored.exists():
                check(np.array_equal(order, np.load(stored)), "Changed traversal")
        visit = np.full(len(pop), len(pop)+1, dtype=np.int32)
        visit[order] = np.arange(1, len(order)+1)
        when = visit[panel]
        if policy != "direct_out":
            i = PLAN["policies"].index(policy)*len(PLAN["seeds"])+PLAN["seeds"].index(seed)
            check(np.array_equal(np.searchsorted(PLAN["budgets"], when), p["stages"][i]), "Stage drift")
        rows.append((policy, seed, when, restarts))
    return rows


def run():
    verify_seal()
    DEST.mkdir(exist_ok=True)
    p, g = load(), load_graph()
    counts = lookup(g, p["src"])
    full_rank = ranking(p, p["count"])
    study = []
    for month in MONTHS:
        sc = Scoring(p, labels(month, p["src"])[0], counts)
        full = sc.score(full_rank[sc.indices])["ndcg"]
        wt = sc.w*sc.ok
        # Fold source weights, IDCG and fixed gain into one per-label factor.
        factor = sc.gain*(wt/sc.idcg)[sc.g]/wt.sum()
        study.append((month, sc, wt, full, weighted(full, wt), factor))
    rows = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for group in pool.map(one_seed, PLAN["seeds"]):
            for policy, seed, when, restarts in group:
                for budget in BUDGETS:
                    seen = when[:len(p["src"])] <= budget
                    keep = (when[len(seen):] <= budget) & seen[p["group"]]
                    ranks = ranking(p, p["count"], keep)
                    for month, sc, wt, full, ref, factor in study:
                        r = ranks[sc.indices]
                        closed = float((factor * DISC[np.clip(r,1,10)-1] * ((r>0)&(r<=10))).sum())
                        opened = weighted(seen*full, wt)
                        rows.append(dict(month=month, policy=policy, seed=seed, budget=budget,
                                         restarts=restarts[budget], reach=weighted(seen, sc.w),
                                         labeled=weighted(seen, wt), closed=closed, open=opened,
                                         relative=closed/ref, open_relative=opened/ref))
            print("Checked seed", group[0][1], flush=True)
    with (REPORT/"curves.csv").open() as f:
        original = {(r["month"],r["policy"],int(r["budget"]),r["mode"]):float(r["ndcg"])
                    for r in csv.DictReader(f)}
    means = []
    for month in MONTHS:
        for policy in POLICIES:
            for b in BUDGETS:
                sample = [r for r in rows if (r["month"], r["policy"],r["budget"]) == (month,policy,b)]
                check(len(sample) == 10, "Incomplete starts")
                values = {k: np.mean([r[k] for r in sample]) for k in ("reach","labeled","closed","open","relative","open_relative")}
                for mode in ("closed","open"):
                    key = (month, policy, b, mode)
                    if key in original:
                        check(abs(values[mode]-original.pop(key))<1e-12, "Original score differs")
                rs = [x["restarts"] for x in sample if x["restarts"] is not None]
                means.append(dict(month=month,policy=policy,budget=b,**values,
                                  restart_min=min(rs,default=None),restart_max=max(rs,default=None),
                                  seed_min=min(x["relative"] for x in sample),
                                  seed_max=max(x["relative"] for x in sample)))
    check(not original, "Unverified original scores")
    table(DEST/"budget_runs.csv", rows)
    table(DEST/"budget_means.csv", means)
    print(len(rows), "seed-month checkpoints verified")


if __name__ == "__main__":
    run()
