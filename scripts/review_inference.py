"""Score locked rankings and compute source-paired, design-weighted percentile intervals."""
import argparse
import csv
from pathlib import Path

import duckdb
import numpy as np

from review_lock import LOCK, PLAN, RULES, verify, select
from review_rankings import DEST
from review_union import CACHE
from wikinav.evaluation import evaluate_source
from wikinav.full_crawl import check, table
from wikinav.full_evaluate import DISC, weighted
from wikinav.full_predict import labels, verify_seal
from wikinav.study_data import click_table
from wikinav.utils import file_digest
from wikinav.vi_study import PREPARED


def future_labels(path, src):
    """Use the same May resolver and keep unknown destinations in the denominator."""
    check(path.name == "clickstream-viwiki-2026-12.tsv.gz", "Supply December 2026 viwiki")
    with duckdb.connect(str(PREPARED / "study.duckdb"), read_only=True) as db:
        click_table(db, path, 10, "quarantine")
        rows = db.execute("""SELECT source,coalesce(target::VARCHAR,concat('oov:',curr)) AS dest,sum(n)
            FROM matched WHERE type='link' AND source IN (SELECT unnest(?))
              AND (target IS NULL OR source!=target) GROUP BY source,dest""", [src.tolist()]).fetchall()
    truth = {}
    for s, t, n in rows:
        truth.setdefault(s, {})[t] = n
    print("December digest", file_digest(path))
    return truth


def score(data, truth, original):
    src = data["src"]
    cols = [*RULES, "static_h", "union_h"] if original else list(RULES)
    out = {key: np.zeros(len(src)) for key in cols}
    ok = np.array([u in truth for u in src])
    if original:
        from wikinav.full_evaluate import load
        p = load()
        check(np.array_equal(p["src"],src), "Original panel")
    for i in np.flatnonzero(ok):
        obs = truth[src[i]]
        gain = {k: np.log2(1+n) for k,n in obs.items()}
        def dcg(values):
            return np.dot(values, DISC[:len(values)])
        ideal = dcg(sorted(gain.values(),reverse=True)[:10])
        for k in RULES:
            ids = [str(t) for t in data[k][i] if t]
            check(len(set(ids)) == len(ids) and str(src[i]) not in ids, "Bad top ten")
            val = dcg([gain.get(v,0.) for v in ids])/ideal
            out[k][i] = val
            if not original:
                ref = evaluate_source(str(src[i]),ids,ids,obs).all_metrics["ndcg@10"]
                check(abs(val-ref) < 1e-12, "Held-out score mismatch")
        if original:
            for key, panel in (("static_h",p), ("union_h",data)):
                vals = [gain.get(str(v),0.) for v in panel["dst"][slice(*panel["ptr"][i:i+2])]]
                out[key][i] = dcg(sorted(vals,reverse=True)[:10])/ideal
    zero = data["stratum"] == "zero"
    for ref, test in (("count","body_hash"),("mix","body_mix")):
        check(np.all(out[test][zero]+1e-12 >= out[ref][zero]), "Zero-history prefix failed")
    if original:
        out["cold_cycles"] = np.where(zero,out["cycles"],out["count"])
    return ok, out


def estimates(data, ok, metrics, month):
    zero = data["stratum"] == "zero"
    contrasts = [("mix","cycles"), ("lowpr","count"), ("mix","count"), ("union","count"),
                 ("body_hash","union"), ("body_mix","union"), ("body_mix","mix"),
                 ("body_hash","count"), ("body_mix","count"), ("body_mix","body_hash")]
    if "union_h" in metrics:
        contrasts.append(("union_h","static_h"))
    keys = [(k,"") for k in metrics] + contrasts
    values = np.column_stack([metrics[a]-metrics[b] if b else metrics[a] for a,b in keys])
    rng = np.random.default_rng(962026)
    groups = [np.flatnonzero(data["stratum"]==k) for k in PLAN["strata"]]
    masks = {"all":ok, "zero":ok & zero}
    bootstrap = {k:[] for k in masks}
    for _ in range(100):
        rep = np.zeros((50,len(ok)))
        for row in rep:
            for ix in groups:
                row[ix] = np.bincount(rng.integers(len(ix),size=len(ix)),minlength=len(ix))
        for group,mask in masks.items():
            w = rep[:,mask]*data["weight"][mask]
            bootstrap[group].append((w@values[mask])/w.sum(axis=1,keepdims=True))
    results = []
    for group,mask in masks.items():
        lo,hi = np.quantile(np.vstack(bootstrap[group]),[.025,.975],axis=0)
        for i,(a,b) in enumerate(keys):
            y = values[mask,i]
            results.append(dict(month=month,scope=group,rule=a,ref=b,n=len(y),
                                estimate=weighted(y,data["weight"][mask]),lo=lo[i],hi=hi[i],
                                wins=int((y>1e-12).sum()) if b else "",
                                losses=int((y< -1e-12).sum()) if b else ""))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["november","original","december"])
    parser.add_argument("--file",type=Path)
    args = parser.parse_args()
    original = args.mode == "original"
    verify_seal()
    verify()
    with np.load(CACHE/"reference.npz" if original else LOCK/"predictions.npz") as z:
        data = dict(z)
    if not original:
        for arr,k in zip(select(),("src","weight","stratum"),strict=True):
            check(np.array_equal(arr,data[k]), "Panel selection changed")
    rows = []
    months = [f"2026-{m:02}" for m in range(7,12)] if original else [
        PLAN["primary_month"] if args.mode=="november" else PLAN["future_month"]]
    for m in months:
        if args.mode=="december":
            check(args.file is not None, "Need --file with December data")
            truth = future_labels(args.file,data["src"])
        else:
            truth = labels(m,data["src"])[0]
        ok, metrics = score(data,truth,original)
        rows.extend(estimates(data,ok,metrics,m))
        print(m, "labeled counts", [int((ok & (data["stratum"]==k)).sum()) for k in PLAN["strata"]],flush=True)
        if not original:
            table(LOCK.parent / ("composition_"+args.mode+".csv"),[
                dict(stratum=k,draw=int(mask.sum()),population=round(data["weight"][mask].sum()),
                     labeled=int((mask & ok).sum())) for k in PLAN["strata"] for mask in [data["stratum"]==k]])
    if original:
        with (DEST/"rankings.csv").open() as f:
            saved = {(r["month"],r["rule"]):r for r in csv.DictReader(f)}
        for r in rows:
            key = r["month"], {"count":"count","mix":"count_mix","lowpr":"count_lowpr",
                               "cycles":"count_cycles"}.get(r["rule"])
            if key in saved and not r["ref"]:
                col = "ndcg" if r["scope"]=="all" else "zero"
                check(abs(float(saved[key][col])-r["estimate"])<1e-12,"Original ranking mismatch")
        table(DEST/"paired_extra.csv",rows)
    else:
        table(DEST/"heldout_november.csv" if args.mode=="november" else LOCK.parent/"heldout_december.csv",rows)
        print([r for r in rows if (r["rule"],r["ref"])==tuple(PLAN["primary"])])


if __name__=="__main__":
    main()
