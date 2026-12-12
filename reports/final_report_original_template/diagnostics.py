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


if __name__ == "__main__":
    main()
