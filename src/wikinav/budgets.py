"""Read the published runs without importing the simulation stack."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean

TABLE = Path("reports/final_report_original_template/tables/followup/budget_runs.csv")
POLICIES = {
    "train_popularity": "Prior traffic",
    "observed_inlinks": "Observed inlinks",
    "bfs": "Breadth-first",
    "random_frontier": "Random frontier",
    "direct_out": "Direct selection",
}


def sustained(points, target):
    """Smallest measured budget that passes here and at every larger checkpoint."""
    first = None
    for budget, score in sorted(points.items(), reverse=True):
        if score < target:
            break
        first = budget
    return first


def load_runs(path, month, mode):
    metric = {"open": "open_relative", "closed": "relative"}[mode]
    runs = defaultdict(lambda: defaultdict(dict))
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["month"] != month:
                continue
            policy, budget, seed = row["policy"], int(row["budget"]), int(row["seed"])
            group = runs[policy][budget]
            value = float(row[metric])
            if seed in group or not 0 <= value <= 1:
                raise ValueError(f"Invalid run for {policy}, budget {budget}, seed {seed}")
            group[seed] = value
    if runs.keys() != POLICIES.keys():
        raise ValueError(f"Missing or unknown policies in {month}")
    expected = set(runs["bfs"])
    for name, budgets in runs.items():
        if len(expected) != 24 or set(budgets) != expected:
            raise ValueError(f"Expected 24 common checkpoints for {name}")
        for budget, values in budgets.items():
            if set(values) != set(range(2601, 2611)):
                raise ValueError(f"Incomplete start sets for {name} at {budget}")
    return runs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", choices=[f"2026-{m:02}" for m in range(7, 12)], default="2026-07")
    parser.add_argument("--mode", choices=["open", "closed"], default="closed")
    parser.add_argument("--target", type=float, default=90, help="Percent of full Count to retain")
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args(argv)
    if not 0 < args.target <= 100:
        parser.error("--target must be greater than 0 and at most 100")
    try:
        runs = load_runs(args.table, args.month, args.mode)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))
    print(f"{args.month} | {args.mode} lists | target {args.target:g}% of full Count")
    print(f"{'Policy':<20}{'Mean':>12}{'All 10':>12}{'At 100k':>12}")
    for policy, label in POLICIES.items():
        grouped = runs[policy]
        means = {k: fmean(v.values()) for k, v in grouped.items()}
        worst = {k: min(v.values()) for k, v in grouped.items()}
        cells = []
        for series in (means, worst):
            k = sustained(series, args.target / 100)
            cells.append(f"{k:,}" if k is not None else "unreached")
        print(f"{label:<20}{cells[0]:>12}{cells[1]:>12}{means[100_000]:>12.2%}")


if __name__ == "__main__":
    main()
