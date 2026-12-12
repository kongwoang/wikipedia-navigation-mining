"""Optional extraction using the original full project and frozen predictions.

Run at repository root with PYTHONPATH=src. The report bundle already has
the resulting per-source DCG components. No training or predictions change.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from wikinav.full_evaluate import Scoring, load, ranking
from wikinav.full_predict import labels, lookup

T = Path(__file__).resolve().parent / "tables"
PROJECT = Path.cwd()
MODELS = ["count", "count_ppr", "count_position", "count_shuffled", "count_pop"]


def main():
    seal = json.loads((T / "freeze.json").read_text())
    name = "results/vi-full-v1/predictions.npz"
    assert hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() == seal["sha256"][name]
    p = load()
    truth, _ = labels("2026-07", p["src"])
    sc = Scoring(p, truth, lookup(None, p["src"]))
    counts = p["train"]
    assert counts[counts > 0].min() == 10
    original = counts[p["count"]]
    values = {}
    for model in MODELS:
        sorted_counts = counts[p[model]]
        assert np.array_equal(original > 0, sorted_counts > 0)
        if model == "count_ppr":
            assert np.array_equal(original, sorted_counts)
        ranks = ranking(p, p[model])[sc.indices]
        top = ranks <= 10
        for group, use in [("known", ~sc.unseen), ("new", sc.unseen)]:
            take = use & top
            component = np.bincount(sc.g[take],
                                    weights=sc.gain[take] / np.log2(1 + ranks[take].astype(float)),
                                    minlength=sc.n)
            values[model + "_" + group] = component / sc.idcg
    with (T / "pair_components.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["source_id", *values])
        for i in np.flatnonzero(sc.ok):
            writer.writerow([p["src"][i], *(values[k][i] for k in values)])


if __name__ == "__main__":
    main()
