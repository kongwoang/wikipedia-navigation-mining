"""Exploratory diagnostics, with no fitting. Run on the archived v1 per-source scores."""
import csv
import json
import hashlib
from pathlib import Path
import numpy as np

T = Path(__file__).resolve().parent / "tables"


def save(name, rows):
    with (T / (name + ".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check_followup(rank):
    """Reaggregate the expanded sweeps, then cross-check the overlapping study tables."""
    from collections import defaultdict

    def read(name):
        with (T / (name + ".csv")).open() as f:
            return list(csv.DictReader(f))

    def close(x, y):
        assert abs(float(x) - float(y)) < 1e-12, (x, y)

    def key(r):
        return r["month"], r["policy"], int(r["budget"])

    runs = defaultdict(list)
    for r in read("followup/budget_runs"):
        runs[key(r)].append(r)
    means = {key(r): r for r in read("followup/budget_means")}
    assert len(means) == len(runs) == 5 * 5 * 24
    for k, r in means.items():
        sample = runs[k]
        assert len(sample) == 10 and {int(x["seed"]) for x in sample} == set(range(2601, 2611))
        for col in ("open", "closed", "relative", "open_relative", "labeled", "reach"):
            close(r[col], sum(float(x[col]) for x in sample) / 10)
        ref = float(rank[k[0], "all", "count"]["ndcg"])
        close(float(r["open"]) / ref, r["open_relative"])
        close(float(r["closed"]) / ref, r["relative"])
        close(r["seed_min"], min(float(x["relative"]) for x in sample))
        close(r["seed_max"], max(float(x["relative"]) for x in sample))
        if k[1] == "direct_out":
            assert all(x["restarts"] == "" for x in sample)
        else:
            rs = [int(x["restarts"]) for x in sample]
            assert (min(rs), max(rs)) == (int(r["restart_min"]), int(r["restart_max"]))
            assert (max(rs) == 0) if k[2] <= 450000 else (min(rs) > 0)
    for r in read("curves"):
        close(means[key(r)][r["mode"]], r["ndcg"])
    for policy, closed, opened in [
        ("train_popularity", 75000, 75000), ("observed_inlinks", 175000, 150000),
        ("bfs", 275000, 250000), ("random_frontier", 375000, 350000),
        ("direct_out", None, 42238),
    ]:
        for col, expected in (("relative", closed), ("open_relative", opened),
                              ("seed_min", None if closed is None else closed + 25000)):
            series = sorted((b, float(r[col])) for (m, p, b), r in means.items()
                            if m == "2026-07" and p == policy)
            first = next((b for i, (b, _) in enumerate(series)
                          if min(v for _, v in series[i:]) >= .9), None)
            assert first == expected, (policy, col, first)
    scores = {(r["month"], r["rule"]): float(r["ndcg"]) for r in read("followup/rankings")}
    course = {(r["month"], r["model"]): r["ndcg"] for r in read("course/ranking")
              if r["scope"] == "all"}
    for k in scores.keys() & course.keys():
        close(scores[k], course[k])
    for r in read("followup/random_comparison"):
        close(r["delta"], scores["2026-07", r["rule"]] - scores["2026-07", r["reference"]])
    grid = {r["rule"]: float(r["ndcg"]) for r in read("followup/june")}
    assert max((x for x in grid if x.startswith("mix_")), key=grid.get) == "mix_0.75"
    for r in read("validation"):
        if r["model"] == "count_ppr" and r["tau"] in {"1", "10"}:
            close(grid["ppr" + r["tau"]], r["ndcg10"])
    embeddings = read("followup/embeddings")
    assert len(embeddings) == 96
    for r in embeddings:
        if r["epochs"] == "2" and r["score"] == "cosine":
            model = "n2v_" + r["kind"] + ("" if r["seed"] == "mean" else "_" + r["seed"])
            close(course[r["month"], model], r["ndcg"])
    hashes = {(r["kind"], r["seed"], r["epochs"]): r["walk_sha256"]
              for r in read("followup/embedding_runs")}
    for seed in ("17", "29", "43"):
        assert hashes["static", seed, "2"] != hashes["weighted", seed, "2"] == hashes["weighted", seed, "4"]
    topics = read("followup/topics")
    assert [sum(int(t[k]) for t in topics) for k in ("graph", "panel", "observed")] == [1300130, 21000, 3904]
    for col in ("count", "count_position", "ppr_local"):
        close(sum(float(t["weighted_share"]) * float(t[col]) for t in topics),
              rank["2026-07", "all", col]["ndcg"])
    spelling = read("followup/spelling")
    assert sum(int(r["unmatched"]) for r in spelling) == 94098
    for r in spelling:
        assert sum(int(r[c]) for c in ("source_only", "target_only", "both")) == int(r["unmatched"])
    for r in read("followup/sql_ceiling"):
        baseline = rank[r["month"], "all", "count"]
        close(r["count"], baseline["ndcg"])
        close(r["static"], baseline["ceiling"])
        assert float(r["coverage"]) >= float(baseline["pair_coverage"])
        assert max(float(r["expanded"]), float(r["static"])) <= float(r["union"]) <= 1
    for r in read("followup/sql_links") + read("followup/revisions"):
        assert 0 <= int(r["found"]) <= int(r["pairs"])
        assert 0 <= int(r["recovered"]) <= int(r["mass"])
    seal = json.loads((T/"followup/holdout_seal.json").read_text())
    assert seal["plan"]["primary"] == ["body_mix", "union"]
    assert seal["graph"]["union"] == 61355544
    composition = read("followup/composition_november")
    assert [int(r["draw"]) for r in composition] == seal["plan"]["draw"]
    assert sum(int(r["population"]) for r in composition) == 334085
    n = sum(int(r["labeled"]) for r in composition)
    assert n == 3604 and int(composition[0]["labeled"]) == 98

    def contrasts(name):
        rows = read("followup/" + name)
        index = {(r["month"], r["scope"], r["rule"], r["ref"]): r for r in rows}
        assert len(index) == len(rows)
        for (month, scope, model, ref), r in index.items():
            val = float(r["estimate"])
            assert float(r["lo"]) <= val <= float(r["hi"])
            if ref:
                x = index[month, scope, model, ""]
                y = index[month, scope, ref, ""]
                close(val, float(x["estimate"]) - float(y["estimate"]))
                assert int(r["wins"]) + int(r["losses"]) <= int(r["n"])
                if scope == "zero" and (model, ref) in [("body_hash", "count"), ("body_mix", "mix")]:
                    assert int(r["losses"]) == 0
            else:
                assert 0 <= val <= 1
        return index

    extra = contrasts("paired_extra")
    heldout = contrasts("heldout_november")
    for scope, size in (("all", n), ("zero", 98)):
        for model in seal["plan"]["methods"]:
            assert int(heldout["2026-11", scope, model, ""]["n"]) == size
    for r in read("followup/sql_ceiling"):
        m = r["month"]
        for col, rule in [("static", "static_h"), ("union", "union_h"),
                          ("count", "count"), ("expanded", "union")]:
            close(r[col], extra[m, "all", rule, ""]["estimate"])
        close(r["cold"], extra[m, "zero", "union", ""]["estimate"])
        for k in ("wins", "losses"):
            assert r[k] == extra[m, "all", "union", "count"][k]

    july = "2026-07"
    traffic = {(r["graph"], r["seed"]): r for r in read("followup/traffic_july")}
    assert len(traffic) == 30
    for r in runs[july, "train_popularity", 100000]:
        for graph in ("static", "without_main", "expanded"):
            t = traffic[graph, r["seed"]]
            assert int(t["restarts"]) == 0
            model, limit = ("union", "union_h") if graph == "expanded" else ("count", "static_h")
            close(t["full"], extra[july, "all", model, ""]["estimate"])
            close(t["oracle"], extra[july, "all", limit, ""]["estimate"])
            if graph != "expanded":
                for col in ("closed", "open"):
                    close(t[col], r[col])
    for r in read("followup/main_page"):
        close(r["original"], rank[july, "all", r["rule"]]["ndcg"])
        assert int(r["mass"]) == 17221 and abs(float(r["without"]) - float(r["original"])) < .0001
    retention = means[july, "direct_out", 42238]
    close(retention["open_relative"], float(retention["open"]) /
          float(extra[july, "all", "count", ""]["estimate"]))
    assert round(float(retention["open"]) / float(extra[july, "all", "cold_cycles", ""]["estimate"]), 4) == .9364
    print("Checked paired estimates, new source counts, traffic replays and Main Page sensitivity.")
    print("Checked 6,000 budget runs, original checkpoints, ranking and extraction summaries.")


def main():
    record = json.loads((T / "evaluation.json").read_text())
    for key, digest in record["tables"].items():
        assert hashlib.sha256((T / (key + ".csv")).read_bytes()).hexdigest() == digest
    design = json.loads((T / "panel_manifest.json").read_text())
    for name, digest in design["outputs"].items():
        assert hashlib.sha256((T / name).read_bytes()).hexdigest() == digest
    snapshots = {}
    for name, digest in sorted(record["scores"].items()):
        path = T / "scores" / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        with np.load(path, allow_pickle=False) as z:
            snapshots[name[7:14]] = dict(z)
    ref = snapshots["2026-07"]
    weights = ref["weight"]
    common = np.logical_and.reduce([z["observed"] for z in snapshots.values()])
    assert common.sum() == record["all_months"]
    rows, effects = [], []
    with (T / "ranking.csv").open() as f:
        rank = {(r["month"], r["scope"], r["model"]): r for r in csv.DictReader(f)}
    with (T / "contrasts.csv").open() as f:
        bfs = {r["month"]: float(r["delta"]) for r in csv.DictReader(f)
               if r["contrast"] == "bfs_open-bfs_closed"}
    for month, z in snapshots.items():
        assert np.array_equal(ref["src"], z["src"])
        assert np.array_equal(weights, z["weight"])
        active = z["observed"]
        for scope, use in [("monthly", active), ("common", common), ("other", active & ~common)]:
            w = weights * use
            row = dict(month=month, scope=scope, n=int(use.sum()), weight_share=w.sum()/weights[active].sum())
            for model in ["count", "count_ppr", "count_position"]:
                row[model] = np.average(z[model], weights=w)
                if scope == "monthly":
                    assert abs(row[model]-float(rank[month, "all", model]["ndcg"])) < 1e-12
            row["open_gain"] = np.average(z["bfs_delta"].mean(axis=1), weights=w)
            if scope == "monthly":
                assert abs(row["open_gain"]-bfs[month]) < 1e-12
            rows.append(row)
        for col in ("count", "count_ppr", "count_position", "open_gain"):
            assert abs(sum(r[col]*r["weight_share"] for r in rows[-2:])-rows[-3][col]) < 1e-12

        # In this design each stratum has a distinct inverse inclusion probability.
        for group, weight in zip(["zero", "low", "medium", "high"], sorted(set(weights), reverse=True)):
            use = active & (weights == weight)
            assert use.sum() == int(rank[month, group, "count"]["observed"])
            for model in ["count_ppr", "count_position"]:
                diff = (z[model]-z["count"])[use]
                win = int((diff > 1e-12).sum())
                loss = int((diff < -1e-12).sum())
                share = weights[use].sum()/weights[active].sum()
                effects.append(dict(month=month, group=group, model=model, n=len(diff), common=int((common & use).sum()),
                                    wins=win, ties=len(diff)-win-loss, losses=loss, delta=diff.mean(),
                                    weight_share=share, contribution=diff.mean()*share))
        for model in ["count_ppr", "count_position"]:
            total = sum(r["contribution"] for r in effects if r["month"] == month and r["model"] == model)
            assert abs(total - (rows[-3][model]-rows[-3]["count"])) < 1e-12
    save("panel", rows)
    save("contributions", effects)
    obs = ref["observed"]
    part = np.genfromtxt(T / "pair_components.csv", names=True, delimiter=",")
    assert np.array_equal(part["source_id"], ref["src"][obs])
    splits = []
    for model in ("count", "count_pop", "count_ppr", "count_shuffled", "count_position"):
        old, new = part[model + "_known"], part[model + "_new"]
        assert np.max(np.abs(old + new - ref[model][obs])) < 1e-12
        a, b = (np.average(v, weights=weights[obs]) for v in (old, new))
        if not splits:
            base_old, base_new = a, b
        splits.append(dict(model=model, known=a, new=b, known_delta=a-base_old,
                           new_delta=b-base_new, total_delta=(a-base_old)+(b-base_new)))
    save("pair_breakdown", splits)
    check_followup(rank)


if __name__ == "__main__":
    main()
