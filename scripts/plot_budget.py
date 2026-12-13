"""Draw the July retention curve and the cost of a stricter target."""
from statistics import fmean

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

from wikinav.budgets import POLICIES, TABLE, load_runs, sustained


def main():
    runs = load_runs(TABLE, "2026-07", "closed")
    ink, muted = "#142E46", "#445D70"
    colors = ["#007565", "#2464AB", "#B34F1F", "#775487"]
    plt.rcParams.update({"font.size": 11, "text.color": ink, "axes.labelcolor": muted,
                         "xtick.color": muted, "ytick.color": muted, "axes.edgecolor": "#B4C6CF"})
    fig, (curve, costs) = plt.subplots(1, 2, figsize=(12, 4.9), width_ratios=(1.55, 1))
    fig.subplots_adjust(left=.075, right=.965, bottom=.21, top=.79, wspace=.34)
    fig.text(.024, .90, "How many pages does each crawler need?", fontsize=20, weight="bold")
    fig.text(.024, .831, "July 2026     /     Fetched destinations only     /     Mean of ten starting sets", color=muted)
    curve.axhline(.90, color=muted, dashes=(3, 3), lw=1)
    curve.text(485000, .84, "90% target", ha="right", color=muted)
    costs.set_axis_off()
    for x, title in [(0, "Crawl order"), (.685, "90%"), (.96, "95%")]:
        costs.text(x, .91, title, weight="bold", ha="left" if not x else "right", transform=costs.transAxes)
    for i, (policy, color) in enumerate(zip(("train_popularity", "observed_inlinks", "bfs", "random_frontier"), colors)):
        points = {k: fmean(v.values()) for k, v in sorted(runs[policy].items())}
        curve.plot(*zip(*points.items()), color=color, marker="oDs^"[i], lw=2.3, ms=4, clip_on=False)
        budget = sustained(points, .9)
        curve.scatter(budget, points[budget], ec=color, fc="white", lw=2, s=68, zorder=6)
        y = .75 - i * .185
        costs.axhline(y+.095, color="#D9E2E8", lw=.85)
        costs.text(0, y, POLICIES[policy], color=color, weight="bold", va="center")
        for x, target in [(.685, .9), (.96, .95)]:
            costs.text(x, y, f"{sustained(points, target):,}", ha="right", va="center", fontsize=12)
    costs.set(xlim=(0, 1), ylim=(0, 1))
    costs.text(0, .005, "First sustained visit count at each target", color=muted, fontsize=10)
    curve.set(xlim=(0, 500000), ylim=(0, 1.04), xlabel="Distinct pages fetched",
              ylabel="Score retained", yticks=[0, .25, .50, .75, 1])
    curve.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    curve.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v else "0"))
    curve.spines[["top", "right"]].set_visible(False)
    curve.grid(axis="y", lw=.6, color="#D9E2E8")
    curve.set_axisbelow(True)
    fig.savefig("docs/figures/budget.png", dpi=170, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
