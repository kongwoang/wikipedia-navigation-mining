"""Replay the temporal, graph-boundary and degree-preserving controls for viwiki."""
import argparse
import gzip
import json
from pathlib import Path
import time

import duckdb
import numpy as np
from scipy import sparse

from .evaluation import aggregate_results, evaluate_source
from .experiment import predictions
from .extension_data import PeriodStore, source_panels
from .extension_experiment import fit_suite, paired
from .extension_models import adaptive_scores, rewire_graph, score_ppr, tie_scores
from .ranking import rank_candidates
from .sparse_models import baseline_scores, fusion, transitions
from .study_data import StudyData, load_study
from .utils import file_digest, write_json
from .vi_study import CONFIG, PREPARED, RAW, ROOT

OUTPUT = Path("reports/viwiki-2026/extensions")
RUN = Path("results/viwiki-2026")
BACKOFF = "M1B_backoff"
PPR = "M3_ppr_h"
FUSION = "M6B_fusion"


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt") as f:
            return json.load(f)
    return json.loads(path.read_text())


def derived(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"Derived output differs in {path}")
    else:
        write_json(path, value)


def packed(path, value):
    temporary = path.with_name(path.name + ".part")
    with gzip.open(temporary, "wt", compresslevel=4, encoding="utf-8") as f:
        json.dump(value, f, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    temporary.replace(path)


def freeze(folder, prediction, selected, scope):
    folder.mkdir(parents=True, exist_ok=True)
    packed(folder / "predictions.json.gz", prediction)
    write_json(folder / "freeze.json", dict(selected=selected, scope=scope, time_ns=time.time_ns(),
        predictions_sha256=file_digest(folder / "predictions.json.gz")))


def load_frozen(folder):
    seal = read(folder / "freeze.json")
    path = folder / "predictions.json.gz"
    if file_digest(path) != seal["predictions_sha256"]:
        raise ValueError(f"Frozen predictions changed in {folder}")
    return read(path)


def score_frozen(prediction, labels, panel):
    summaries, rows = {}, {}
    for model, by_source in prediction.items():
        results = []
        for source in panel:
            row = by_source[source]
            scores = row["scores"]
            results.append(evaluate_source(source, list(scores), row["ranked"], labels.get(source, {})))
        summaries[model] = aggregate_results(results)
        rows[model] = [r.as_dict() for r in results]
    return summaries, rows


def finish_stage(folder, store, months, panels, contrasts):
    seal = read(folder / "freeze.json")
    predictions_by_model = load_frozen(folder)
    ids = [s for panel in panels.values() for s in panel]
    for month in months:
        if (folder / f"{month}.json").exists():
            continue
        opened = time.time_ns()
        labels, audit = store.period(month, ids)
        packed(folder / f"{month}-labels.json.gz", labels)
        result = {}
        for key, panel in panels.items():
            metrics, rows = score_frozen(predictions_by_model, labels, panel)
            result[key] = dict(metrics=metrics,
                contrasts={a + " - " + b: paired(rows, a, b) for a, b in contrasts})
        write_json(folder / f"{month}.json", dict(panels=result, audit=audit, test_read_ns=opened))
        if opened <= seal["time_ns"]:
            raise ValueError("Test scoring preceded freeze")
    write_json(folder / "completion.json", dict(months=months, panels=panels, contrasts=contrasts,
        artifacts={p.name:file_digest(p) for p in folder.iterdir() if p.is_file() and p.name != "completion.json"}))


def check_stage(folder):
    done = read(folder / "completion.json")
    for filename, checksum in done["artifacts"].items():
        if file_digest(folder / filename) != checksum:
            raise ValueError(f"Changed extension evidence {folder / filename}")
    pred = load_frozen(folder)
    # Rebuild rankings from scores once, independently of the stored rankings.
    for model in pred.values():
        for source, row in model.items():
            if rank_candidates(source, list(row["scores"]), row["scores"], k=20, seed=2026) != row["ranked"]:
                raise ValueError(f"Invalid frozen ranking in {folder} for {source}")
    for month in done["months"]:
        stored = read(folder / f"{month}.json")
        if stored["test_read_ns"] <= read(folder / "freeze.json")["time_ns"]:
            raise ValueError("Invalid evaluation chronology")
        labels = read(folder / f"{month}-labels.json.gz")
        for key, panel in done["panels"].items():
            metrics, rows = score_frozen(pred, labels, panel)
            if metrics != stored["panels"][key]["metrics"]:
                raise ValueError(f"Metric replay mismatch in {folder}, {month}, {key}")
            for a, b in done["contrasts"]:
                if paired(rows, a, b) != stored["panels"][key]["contrasts"][a + " - " + b]:
                    raise ValueError(f"Contrast replay mismatch in {folder}, {month}, {key}")
    return sum(len(panel) for panel in done["panels"].values()) * len(done["months"]) * len(pred)


def historical_graph(prepared, source_ids, manifest):
    with duckdb.connect(str(prepared / "study.duckdb"), read_only=True) as con:
        nodes = con.execute("""SELECT c.id,c.title,coalesce(p.n,0) popularity,coalesce(t.traffic,0) traffic
            FROM cohort c LEFT JOIN popularity p ON c.id=p.t LEFT JOIN traffic t ON c.id=t.s ORDER BY c.id""").fetchnumpy()
        edges = con.execute("SELECT s,t FROM h").fetchnumpy()
        clicks = con.execute("""SELECT tr.* FROM train tr JOIN cohort a ON tr.s=a.id JOIN cohort b ON tr.t=b.id""").fetchnumpy()
    ids = nodes["id"]
    shape = (len(ids), len(ids))
    def matrix(rows, weights):
        return sparse.csr_matrix((weights, (np.searchsorted(ids, rows["s"]), np.searchsorted(ids, rows["t"]))), shape=shape)
    h = matrix(edges, np.ones(len(edges["s"]), dtype=float))
    c = matrix(clicks, clicks["n"])
    idx = {str(v):i for i, v in enumerate(ids)}
    return StudyData(list(idx), list(nodes["title"]), h, c, [idx[s] for s in source_ids],
        dict(popularity=nodes["popularity"], traffic=nodes["traffic"],
             out_degree_full=np.diff(h.indptr), in_degree_full=np.asarray(h.sum(axis=0)).ravel()), manifest)


def boundary_models(data, selected, tau):
    b = baseline_scores(data, "backoff", **selected[BACKOFF])
    h, _ = score_ppr(data, data.adjacency, selected[PPR]["damping"])
    scores = {BACKOFF:b, PPR:h, FUSION:fusion(b, h, selected[FUSION]["lambda"]),
              "M1_local":baseline_scores(data, "local"), "topology_tie":tie_scores(data, h),
              "adaptive_fusion":adaptive_scores(data, b, h, tau)}
    for name, mode in [("M4C_ppr_c","C"), ("M4H_ppr_wh","WH")]:
        params = selected[name]
        scores[name], _ = score_ppr(data, transitions(data, mode, mu=params.get("mu",100.)), params["damping"])
    return {m:predictions(data, v, 2026) for m, v in scores.items()}


def candidate_ids(data, source):
    return {data.ids[i] for i in data.candidates(source)}


def run(prepared, raw, run_folder, output):
    output.mkdir(parents=True, exist_ok=True)
    code = ["vi_robustness", "extension_experiment", "extension_models", "extension_data"]
    signature = {"extension_code":{k:file_digest(Path(__file__).with_name(k+".py")) for k in code},
                 "rolling_tests":read(prepared/"manifest.json")["protocol"]["rolling_tests"],
                 "main_signature":read(run_folder/"main/run_signature.json"),
                 "main_freeze":file_digest(run_folder/"main/freeze.json"),
                 "prepared":file_digest(prepared/"manifest.json"), "config":file_digest(CONFIG),
                 "protocol":file_digest(ROOT/"docs/VIWIKI_BENCHMARK_PROTOCOL.md")}
    sig_path = output/"signature.json"
    if sig_path.exists() and read(sig_path) != signature:
        raise ValueError("Inputs changed since extension freeze")
    derived(sig_path, signature)
    small = load_study(prepared)
    ids = [small.ids[i] for i in small.queries]
    config = small.manifest["protocol"]
    tests = config["test_months"]
    sequence = [*config["train_months"], config["validation_month"], *tests, *config["rolling_tests"]]
    panels = source_panels(prepared, ids)
    all_ids = [s for panel in panels.values() for s in panel]
    full = historical_graph(prepared, all_ids, small.manifest)
    store = PeriodStore(prepared, raw, run_folder / "vi-periods.duckdb", edition=config["edition"])
    try:
        for month in config["rolling_tests"]:
            folder = output / ("rolling-" + month)
            folder.mkdir(exist_ok=True)
            if (folder / "completion.json").exists():
                continue
            i = sequence.index(month)
            train, val = sequence[i-4:i-1], sequence[i-1]
            if not (folder / "freeze.json").exists():
                if store.con.execute("SELECT count(*) FROM loaded WHERE month=?", [month]).fetchone()[0]:
                    raise ValueError("Rolling test already parsed without a freeze")
                graph = store.training(small, train)
                labels, _ = store.period(val, ids)
                prediction, selected = fit_suite(graph, labels, folder)
                freeze(folder, prediction, selected, dict(train=train, validation=val, test=month))
            finish_stage(folder, store, [month], {"original":ids}, [
                (FUSION,BACKOFF), ("topology_tie","M1_local"), ("topology_tie",BACKOFF),
                ("adaptive_fusion",BACKOFF), ("CycleRank",PPR)])
            print("Completed rolling", month, flush=True)

        selected = read(run_folder / "main/freeze.json")["selected"]
        for a, b in zip(small.queries, full.queries[:len(ids)], strict=True):
            if candidate_ids(small, a) != candidate_ids(full, b):
                raise ValueError("Boundary control changed a candidate set")
        # Select the adaptive-fusion constant on the original validation month only,
        # then keep all parameters identical across contexts and panels.
        val, _ = store.period(config["validation_month"], ids)
        b = baseline_scores(small, "backoff", **selected[BACKOFF])
        h, _ = score_ppr(small, small.adjacency, selected[PPR]["damping"])
        tau_scores = {}
        for tau in [10.,100.,1000.]:
            pred = predictions(small, adaptive_scores(small, b, h, tau), 2026)
            metrics, _ = score_frozen({"adaptive":pred}, val, ids)
            tau_scores[tau] = metrics["adaptive"]["all"]["ndcg@10"]["macro"]
        tau = max(tau_scores, key=tau_scores.get)
        names = [BACKOFF,PPR,FUSION,"M4C_ppr_c","M4H_ppr_wh"]
        settings = {**{k:selected[k] for k in names}, "adaptive_tau":tau}
        for context, data, groups in [("induced",small,{"2026":ids}), ("cohort",full,panels)]:
            folder = output / ("boundary-"+context)
            if (folder / "completion.json").exists():
                continue
            if not (folder / "freeze.json").exists():
                models = boundary_models(data, selected, tau)
                freeze(folder, models, settings, dict(graph=context, nodes=len(data.ids), edges=data.adjacency.nnz,
                    candidates_identical=True, validation_tau=tau_scores, exploratory=True))
            finish_stage(folder, store, tests, groups, [(FUSION,BACKOFF), ("topology_tie","M1_local")])
            print("Completed boundary", context, flush=True)
        folder = output/"degree-null"
        if not (folder/"completion.json").exists():
            if not (folder/"freeze.json").exists():
                models, audits = {}, {}
                weight = selected[FUSION]["lambda"]
                for scenario in ["observed",101,102,103,104,105]:
                    if scenario == "observed":
                        scores = h
                    else:
                        graph, audit = rewire_graph(small.adjacency, small.queries, scenario)
                        scores, diag = score_ppr(small, graph, selected[PPR]["damping"])
                        audits[scenario] = {**audit, "max_residual":max(x["residual"] for x in diag.values())}
                    models[f"ppr_{scenario}"] = predictions(small, scores, 2026)
                    models[f"fusion_{scenario}"] = predictions(small, fusion(b, scores, weight), 2026)
                    print("Scored degree control", scenario, flush=True)
                freeze(folder, models, settings, dict(audits=audits, exploratory=True))
            finish_stage(folder, store, tests, {"original":ids}, [])
    finally:
        store.close()
    # Paired boundary deltas for each original query, retaining identical support.
    by_graph = {g:load_frozen(output/("boundary-"+g)) for g in ["induced","cohort"]}
    diffs = {}
    for month in tests:
        labels = read(output/"boundary-cohort"/f"{month}-labels.json.gz")
        rows = {g:score_frozen(pred, labels, ids)[1] for g, pred in by_graph.items()}
        diffs[month] = {m:paired({g:r[m] for g,r in rows.items()}, "cohort", "induced") for m in rows["cohort"]}
    derived(output/"boundary_contrasts.json", diffs)


def verify(output):
    stages = sorted(p.parent for p in output.glob("*/completion.json"))
    expected = {"rolling-"+m for m in read(output/"signature.json")["rolling_tests"]}
    # All three rolling windows, two graph contexts and the degree control are mandatory.
    if len(stages) != 6 or not {"boundary-induced","boundary-cohort","degree-null",*expected} <= {p.name for p in stages}:
        raise ValueError("Incomplete Vietnamese extension")
    totals = {p.name:check_stage(p) for p in stages}
    boundary = read(output/"boundary_contrasts.json")
    folder = output/"boundary-induced"
    primary = read(folder/"completion.json")
    ids = primary["panels"]["2026"]
    models = {g:load_frozen(output/("boundary-"+g)) for g in ["induced","cohort"]}
    for m in primary["months"]:
        labels = read(folder/f"{m}-labels.json.gz")
        rows = {g:score_frozen(p,labels,ids)[1] for g,p in models.items()}
        rebuilt = {name:paired({g:r[name] for g,r in rows.items()}, "cohort","induced") for name in rows["cohort"]}
        if rebuilt != boundary[m]:
            raise ValueError("Paired boundary replay mismatch")
    derived(output/"verification.json", dict(source_model_months=totals, total=sum(totals.values())))
    print("Verified extension evaluations", totals, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["run","verify"])
    p.add_argument("--prepared", type=Path, default=PREPARED)
    p.add_argument("--raw", type=Path, default=RAW)
    p.add_argument("--run", type=Path, default=RUN)
    p.add_argument("--output", type=Path, default=OUTPUT)
    args = p.parse_args()
    if args.stage == "run":
        run(args.prepared, args.raw, args.run, args.output)
    else:
        verify(args.output)
