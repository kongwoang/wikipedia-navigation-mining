"""Publish portable rolling examples and supplementary analyses from frozen results."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from wikinav.evaluation import aggregate_results, evaluate_source
from wikinav.extension_demo import build as build_demo
from wikinav.study_data import literal
from wikinav.utils import file_digest, write_json
from wikinav.vi_robustness import BACKOFF, FUSION, PPR, OUTPUT, PREPARED, RUN, load_frozen, read

DISPLAY = ["M1_local", BACKOFF, "topology_tie", FUSION, "adaptive_fusion", PPR, "CycleRank"]


def table(path, rows):
    with path.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def publish(extension, prepared, work, output):
    verification = read(extension/"verification.json")
    periods = read(extension/"signature.json")["rolling_tests"]
    sample = read(prepared/"manifest.json")
    queries, rows, controls, seed_rows, mech = [], [], [], [], []
    labels_by_period = {m:read(extension/f"rolling-{m}"/f"{m}-labels.json.gz") for m in periods}
    common = set.intersection(*(set(v) for v in labels_by_period.values()))
    with duckdb.connect(str(work/"vi-periods.duckdb"), read_only=True) as con:
        con.execute(f"ATTACH {literal(prepared/'study.duckdb')} AS historical (READ_ONLY)")
        for month, labels in labels_by_period.items():
            folder = extension/f"rolling-{month}"
            preds = load_frozen(folder)
            scope = read(folder/"freeze.json")["scope"]
            panel = read(folder/"completion.json")["panels"]["original"]
            metrics = read(folder/f"{month}.json")["panels"]["original"]["metrics"]
            titles_needed = set(panel)
            for model in DISPLAY:
                for s, p in preds[model].items():
                    titles_needed.update(p["ranked"][:10])
            titles_needed.update(t for v in labels.values() for t in v)
            target_ids = ",".join(str(int(t)) for t in titles_needed if t.isdigit())
            titles = {str(i):name for i,name in con.execute(f"SELECT id,title FROM historical.pages WHERE id IN ({target_ids})").fetchall()}
            days = ",".join(map(literal, scope["train"]))
            ids = ",".join(str(int(s)) for s in panel)
            counts = {(str(s),str(t)):int(n) for s,t,n in con.execute(
                f"SELECT s,t,sum(n) FROM months WHERE month IN ({days}) AND s IN ({ids}) GROUP BY s,t").fetchall()}
            for model, pred in preds.items():
                observed = [evaluate_source(s, list(pred[s]["scores"]), pred[s]["ranked"], labels[s]) for s in sorted(common)]
                v = metrics[model]
                rows.append(dict(month=month, model=model, observable=v["q_all"], macro_ndcg=v["all"]["ndcg@10"]["macro"],
                    weighted_ndcg=v["all"]["ndcg@10"]["traffic_weighted"], coverage=v["mass_candidate_coverage"],
                    common_sources=len(common), common_macro_ndcg=aggregate_results(observed)["all"]["ndcg@10"]["macro"]))
            for mode in ("H","WH"):
                values = [metrics[f"N2V_{mode}_s{s}"]["all"]["ndcg@10"]["macro"] for s in [17,29,43]]
                seed_rows.append(dict(month=month, mode=mode, mean=mean(values), sample_sd=stdev(values), minimum=min(values), maximum=max(values)))
            for s in panel:
                future = labels.get(s,{})
                support = preds[BACKOFF][s]["scores"]
                target_set = set(future)
                shown = {}
                for model in DISPLAY:
                    p = preds[model][s]
                    if p["scores"].keys() != support.keys():
                        raise ValueError("Candidate mismatch in demo")
                    top = p["ranked"][:10]
                    target_set.update(top)
                    ndcg = evaluate_source(s, list(support), p["ranked"], future).all_metrics["ndcg@10"]
                    shown[model] = dict(ranked=top, ndcg=ndcg, scores={t:p["scores"][t] for t in top})
                    if future:
                        ideal = sum(math.log2(1+n)/math.log2(i+2) for i,n in enumerate(sorted(future.values(),reverse=True)[:10]))
                        gains = [math.log2(1+future.get(t,0))/math.log2(i+2)/ideal for i,t in enumerate(top)]
                        seen = sum(g for t,g in zip(top,gains) if counts.get((s,t),0)>0)
                        unseen = sum(g for t,g in zip(top,gains) if counts.get((s,t),0)==0)
                        if not math.isclose(seen+unseen, ndcg, abs_tol=1e-12):
                            raise ValueError("Nonadditive decomposition")
                        mech.append(dict(month=month, source=s, title=titles[s], model=model, observed_ndcg=seen, unobserved_ndcg=unseen))
                targets = {t:dict(title=titles.get(t,t.removeprefix("oov:")),train=counts.get((s,t),0),future=future.get(t,0),
                                  eligible=t in support) for t in sorted(target_set)}
                queries.append(dict(month=month,id=s,title=titles[s],scope=scope,models=shown,
                                    candidates=len(support),future_pairs=len(future),targets=targets))
    for folder in sorted(extension.glob("*/completion.json")):
        done = read(folder)
        for m in done["months"]:
            for group, p in read(folder.parent/f"{m}.json")["panels"].items():
                for name, v in p["metrics"].items():
                    controls.append(dict(study=folder.parent.name, month=m, panel=group, model=name,
                        sources=v["q_all"], candidate_mass_coverage=v["mass_candidate_coverage"],
                        macro_ndcg=v["all"]["ndcg@10"]["macro"],weighted_ndcg=v["all"]["ndcg@10"]["traffic_weighted"]))
    for name, values in [("rolling",rows),("controls",controls),("embedding_seeds",seed_rows),("source_mechanism",mech)]:
        table(output/(name+".csv"), values)
    labels = {BACKOFF:"Markov backoff",FUSION:"Fusion",PPR:"PPR liên kết","CycleRank":"CycleRank"}
    fig, (ax,ci) = plt.subplots(1,2,figsize=(10.2,3.9),layout="constrained")
    for name,title in labels.items():
        ax.plot(periods,[r["macro_ndcg"] for r in rows if r["model"]==name],marker="o",label=title)
    ax.set(ylabel="Full macro NDCG@10",title="Dự đoán tháng kế tiếp",ylim=(0,.56))
    ax.legend(fontsize=8)
    for i,m in enumerate(periods):
        v = read(extension/f"rolling-{m}"/f"{m}.json")["panels"]["original"]["contrasts"][FUSION+" - "+BACKOFF]
        mid = v["difference"]
        ci.errorbar(mid,i,xerr=[[mid-v["ci95"][0]],[v["ci95"][1]-mid]],fmt="o",capsize=4,color="#16747a")
    ci.axvline(0,ls="--",color="grey",linewidth=1)
    ci.set(yticks=range(len(periods)),yticklabels=periods,xlabel="Fusion trừ Markov, khoảng tin cậy 95%",title="Chênh lệch theo bài nguồn")
    for ext in ["png","svg"]:
        fig.savefig(output/("rolling."+ext),dpi=150)
    plt.close(fig)
    full = sample["full"]
    write_json(output/"demo_data.json",dict(queries=queries,models=DISPLAY,months=periods,
        graph_caption=f"Đồ thị ngày {sample['protocol']['snapshot']} có {full['sample_nodes']:,} bài trong mẫu.".replace(",","."),
        graph_credit="bản lưu Wikipedia tiếng Việt ngày 01/05/2026"))
    build_demo(output)
    html = (output/"demo.html").read_text()
    embed = html.split('<script id="payload" type="application/json">',1)[1].split('</script>',1)[0]
    if json.loads(embed) != read(output/"demo_data.json"):
        raise ValueError("Demo payload mismatch")
    write_json(output/"manifest.json", dict(extension_verified=verification["total"], overlapping_sources=len(common),
        demo_source_model_months=len(queries)*len(DISPLAY),
        sha256={p.name:file_digest(p) for p in output.iterdir() if p.is_file()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extension",type=Path,default=OUTPUT)
    parser.add_argument("--prepared",type=Path,default=PREPARED)
    parser.add_argument("--run",type=Path,default=RUN)
    parser.add_argument("--output",type=Path,default=Path("reports/viwiki-2026/robustness"))
    a = parser.parse_args()
    if a.output.exists():
        raise FileExistsError(f"Choose a fresh report output: {a.output}")
    a.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp)/"views"
        stage.mkdir()
        publish(a.extension,a.prepared,a.run,stage)
        stage.rename(a.output)
