"""Separate candidate recovery from ranking gains on fixed and held-back source panels."""
import argparse
from collections import defaultdict
from contextlib import closing
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import duckdb
import numpy as np
from scipy import sparse

from .evaluation import aggregate_results, evaluate_source, paired_bootstrap
from .experiment import save_table
from .extension_data import PeriodStore
from .extension_models import PreparedPPR
from .ranking import rank_candidates
from .study_data import literal
from .utils import digest, file_digest, write_json
from .vi_expansion_data import DATA, PROTOCOL
from .vi_robustness import packed, read
from .vi_study import CATALOG, PREPARED, RAW

OUTPUT = Path("reports/viwiki-2026/expansion")
MODELS = ("markov", "popularity", "ppr", "position", "click_popularity", "click_position", "click_shuffled_position")
SCOPES = ("core","expanded")
TESTS = ("2026-07","2026-08")


def build_features(prepared, data, selection):
    with duckdb.connect() as con:
        con.execute(f"ATTACH {literal(prepared/'study.duckdb')} AS historical (READ_ONLY)")
        core = {r[0] for r in con.execute("SELECT id FROM historical.cohort").fetchall()}
        source_titles = dict(con.execute("SELECT id,title FROM historical.cohort").fetchall())
        edges = con.execute("SELECT * FROM read_parquet(?)",[str(data/"edges.parquet")]).fetchnumpy()
        rows = con.execute("""SELECT a.s,a.t,a.pos,a.in_core,p.title,coalesce(tr.n,0),coalesce(pop.n,0)
            FROM read_parquet(?) a JOIN historical.pages p ON p.id=a.t
            LEFT JOIN historical.train tr ON tr.s=a.s AND tr.t=a.t LEFT JOIN historical.popularity pop ON pop.t=a.t
            ORDER BY a.s,a.t""",[str(data/"candidates.parquet")]).fetchall()
    features = defaultdict(dict)
    for s,t,pos,in_core,title,n,pop in rows:
        features[str(s)][str(t)] = dict(position=pos,core=in_core,title=title,train=int(n),popularity=int(pop))
    graphs = {}
    for name, panel in selection["panels"].items():
        ids = np.array(sorted(core | set(selection["outside"][name])),dtype=np.int64)
        mask = np.isin(edges["s"],ids) & np.isin(edges["t"],ids)
        s,t = (np.searchsorted(ids,edges[k][mask]) for k in ("s","t"))
        graph = sparse.csr_matrix((np.ones(len(s)),(s,t)),shape=(len(ids),len(ids)))
        solver = PreparedPPR(graph)
        worst = 0.
        for source in panel:
            idx = int(np.searchsorted(ids,int(source)))
            local = graph.indices[graph.indptr[idx]:graph.indptr[idx+1]]
            if {str(i) for i in ids[local]} != set(features[source]):
                raise ValueError("Expanded graph and ranked candidates differ")
            probs, diag = solver.solve(idx,damping=.15)
            worst = max(worst,diag["residual"])
            for i in local:
                features[source][str(ids[i])]["ppr"] = float(probs[i])
        graphs[name] = dict(nodes=len(ids),edges=int(graph.nnz),ppr_max_residual=worst)
    return dict(features), {s:source_titles[int(s)] for s in features}, graphs


def model_scores(source, features, model, tau=1.):
    targets = list(features)
    counts = {t:features[t]["train"] for t in targets}
    if model=="markov":
        # The locked backoff (mu=10, eta=0) ranks by count, ties by project hash.
        mass = sum(counts.values())+10
        return {t:(n+10/len(targets))/mass for t,n in counts.items()}
    if model=="ppr":
        return {t:features[t]["ppr"] for t in targets}
    if model=="popularity":
        return {t:features[t]["popularity"] for t in targets}
    if model=="position":
        return {t:1/features[t]["position"] for t in targets}
    if model=="click_popularity":
        prior = {t:features[t]["popularity"]+1 for t in targets}
    elif model=="click_position":
        prior = {t:1/features[t]["position"] for t in targets}
    elif model=="click_shuffled_position":
        shuffled = sorted(targets,key=lambda t:(digest(["position-control",2026,source,t]),t))
        prior = {t:1/i for i,t in enumerate(shuffled,1)}
    else:
        raise ValueError(f"Unknown model {model}")
    total = math.fsum(prior.values())
    return {t:counts[t] + tau*prior[t]/total for t in targets}


def ranks(source, features, model, tau):
    scores = model_scores(source,features,model,tau)
    core = {t:v for t,v in scores.items() if features[t]["core"]}
    return {scope:rank_candidates(source,list(row),row,k=20,seed=2026)
            for scope,row in (("core",core),("expanded",scores))}


def choose(features, original, validation):
    selected, trials = {}, []
    for model in ("click_popularity","click_position"):
        best = -1.
        for tau in [1.,10.,100.,1000.]:
            evaluated = [evaluate_source(s,list(features[s]),ranks(s,features[s],model,tau)["expanded"],
                                         validation.get(s,{})) for s in original]
            value = aggregate_results(evaluated)["all"]["ndcg@10"]["macro"]
            trials.append(dict(model=model,tau=tau,macro_ndcg=value,observed_sources=sum(r.label_pairs>0 for r in evaluated)))
            if value>best+1e-15:
                selected[model],best=tau,value
    selected["click_shuffled_position"]=selected["click_position"]
    return selected,trials


def predict(features, selected):
    return {s:{m:ranks(s,f,m,selected.get(m,1.)) for m in MODELS} for s,f in features.items()}


def dcg(counts):
    return math.fsum(math.log2(1+n)/math.log2(i+2) for i,n in enumerate(counts))


def summarize(bundle):
    features, frozen, panels, labels_by_month = (bundle[k] for k in ("features","ranks","panels","labels"))
    metrics, contrasts, coverage, decomposition, examples = [], [], [], [], []
    for name, panel in panels.items():
        for month,labels in labels_by_month.items():
            groups = {(m,scope):[] for m in MODELS for scope in SCOPES}
            oracle = {scope:[] for scope in SCOPES}
            parts = defaultdict(list)
            recovered = defaultdict(int)
            added_mass = 0
            for s in panel:
                f, future = features[s],labels.get(s,{})
                supports = {"core":[t for t in f if f[t]["core"]],"expanded":list(f)}
                added = set(supports["expanded"])-set(supports["core"])
                added_mass += sum(n for t,n in future.items() if t in added)
                for scope,targets in supports.items():
                    for m in MODELS:
                        top = frozen[s][m][scope]
                        groups[m,scope].append(evaluate_source(s,targets,top,future))
                    if future:
                        ideal = dcg(sorted(future.values(),reverse=True)[:10])
                        ceiling = dcg(sorted((future.get(t,0) for t in targets),reverse=True)[:10])/ideal
                        oracle[scope].append(ceiling)
                if not future:
                    continue
                for m in MODELS:
                    old = frozen[s][m]["core"][:10]
                    new = frozen[s][m]["expanded"][:10]
                    contribution = dcg([future.get(t,0) if t in added else 0 for t in new])/ideal
                    old_change = (dcg([future.get(t,0) if t not in added else 0 for t in new])-dcg([future.get(t,0) for t in old]))/ideal
                    actual = groups[m,"expanded"][-1].all_metrics["ndcg@10"]-groups[m,"core"][-1].all_metrics["ndcg@10"]
                    if not math.isclose(actual,contribution+old_change,abs_tol=1e-12):
                        raise ValueError("Candidate expansion decomposition failed")
                    parts[m].append((contribution,old_change))
                    new_clicks = sum(future.get(t,0) for t in new if t in added)
                    recovered[m] += new_clicks
                    if m=="markov":
                        hits = [(t,future[t],i) for i,t in enumerate(new,1) if t in added and future.get(t)]
                        examples.append(dict(panel=name,month=month,source=s,title=bundle["titles"][s],delta=actual,
                            new_target_hits=hits,first_new_target=f[hits[0][0]]["title"] if hits else ""))
            for (m,scope),results in groups.items():
                v = aggregate_results(results)
                metrics.append(dict(panel=name,month=month,model=m,scope=scope,observable=v["q_all"],
                    macro_ndcg=v["all"]["ndcg@10"]["macro"],weighted_ndcg=v["all"]["ndcg@10"]["traffic_weighted"],
                    macro_recall10=v["all"]["recall@10"]["macro"],mrr10=v["all"]["mrr@10"]["macro"]))
                if m=="markov":
                    coverage.append(dict(panel=name,month=month,scope=scope,queries=len(panel),observable=v["q_all"],
                        with_candidate=v["q_conditional"],all_clicks=v["label_mass"],eligible_clicks=v["eligible_mass"],
                        click_coverage=v["mass_candidate_coverage"],pair_coverage=v["pair_candidate_coverage"],
                        macro_oracle_ndcg=math.fsum(oracle[scope])/len(oracle[scope])))
            for m,items in parts.items():
                decomposition.append(dict(panel=name,month=month,model=m,observable=len(items),
                    ndcg_from_new=math.fsum(v[0] for v in items)/len(items),ndcg_change_on_old=math.fsum(v[1] for v in items)/len(items),
                    eligible_new_clicks=added_mass,new_clicks_in_top10=recovered[m],new_click_recall10=recovered[m]/added_mass if added_mass else None))
            comparisons = {"candidate_expansion":(("markov","expanded"),("markov","core")),
                "position_vs_pop_prior":(("click_position","expanded"),("click_popularity","expanded")),
                "position_vs_shuffled":(("click_position","expanded"),("click_shuffled_position","expanded")),
                "position_vs_markov":(("click_position","expanded"),("markov","expanded"))}
            for key,(left,right) in comparisons.items():
                source_values = lambda k:{r.source:r.all_metrics["ndcg@10"] for r in groups[k] if r.label_mass}
                b = paired_bootstrap(source_values(left),source_values(right),seed=2026,resamples=2000)
                contrasts.append(dict(panel=name,month=month,contrast=key,delta=b["difference"],lo=b["ci95"][0],hi=b["ci95"][1],n=b["sources"]))
    return dict(metrics=metrics,contrasts=contrasts,coverage=coverage,decomposition=decomposition,examples=examples)


def run(prepared, raw, data, output, work):
    manifest = read(data/"manifest.json")
    if manifest["public_protocol_sha256"]!=file_digest(PROTOCOL) or manifest["base_manifest_sha256"]!=file_digest(prepared/"manifest.json"):
        raise ValueError("Changed preparation inputs")
    for name,sha in manifest["artifacts"].items():
        if file_digest(data/name)!=sha:
            raise ValueError(f"Changed data artifact {name}")
    selection = read(data/"selection.json")
    work.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    stamp = output/"frozen"
    evaluation = output/"evaluation"
    if not stamp.exists():
        features,titles,graphs = build_features(prepared,data,selection)
    with closing(PeriodStore(prepared,raw,work/"labels.duckdb",edition="viwiki")) as store:
        if not stamp.exists():
            if store.con.execute("SELECT count(*) FROM loaded WHERE month IN (?,?)",TESTS).fetchone()[0]:
                raise ValueError("Test labels precede freeze in this run")
            val,audit = store.period("2026-06",selection["panels"]["original"])
            selected,trials = choose(features,selection["panels"]["original"],val)
            pred = predict(features,selected)
            with TemporaryDirectory(dir=output) as tmp:
                f = Path(tmp)/"freeze"
                f.mkdir()
                packed(f/"features.json.gz",features)
                packed(f/"ranks.json.gz",pred)
                packed(f/"validation.json.gz",val)
                write_json(f/"sources.json",dict(panels=selection["panels"],titles=titles,excluded=selection["previous_source_ids"]))
                save_table(f/"validation_trials.csv",trials)
                write_json(f/"freeze.json",dict(selected=selected,graphs=graphs,validation_audit=audit,
                    data_sha256=file_digest(data/"manifest.json"),protocol_sha256=file_digest(PROTOCOL),
                    code_sha256=file_digest(Path(__file__)),frozen_at_ns=time.time_ns(),
                    files={p.name:file_digest(p) for p in f.iterdir()}))
                f.rename(stamp)
        info = read(stamp/"freeze.json")
        if info["data_sha256"]!=file_digest(data/"manifest.json") or info["code_sha256"]!=file_digest(Path(__file__)):
            raise ValueError("Existing freeze differs from this run")
        if not evaluation.exists():
            bundle = load_inputs(stamp)
            ids = sum(bundle["panels"].values(),[])
            with TemporaryDirectory(dir=output) as tmp:
                dest=Path(tmp)/"evaluation"
                dest.mkdir()
                labels, audits = {}, {}
                for month in TESTS:
                    start = time.time_ns()
                    labels[month],audit = store.period(month,ids)
                    audits[month]=dict(read_ns=start,audit=audit)
                packed(dest/"labels.json.gz",labels)
                write_json(dest/"audits.json",audits)
                results=summarize({**bundle,"labels":labels})
                for name,rows in results.items():
                    if name=="examples":
                        packed(dest/"examples.json.gz",rows)
                    else:
                        save_table(dest/(name+".csv"),rows)
                write_json(dest/"manifest.json",dict(freeze_sha256=file_digest(stamp/"freeze.json"),
                    files={p.name:file_digest(p) for p in dest.iterdir()}))
                dest.rename(evaluation)


def load_inputs(stamp):
    info = read(stamp/"freeze.json")
    for name,sha in info["files"].items():
        if file_digest(stamp/name)!=sha:
            raise ValueError(f"Changed frozen file {name}")
    return {**read(stamp/"sources.json"),"features":read(stamp/"features.json.gz"),"ranks":read(stamp/"ranks.json.gz")}


def verify(output):
    stamp,evaluation=output/"frozen",output/"evaluation"
    info=read(stamp/"freeze.json")
    ev=read(evaluation/"manifest.json")
    if file_digest(stamp/"freeze.json")!=ev["freeze_sha256"] or file_digest(PROTOCOL)!=info["protocol_sha256"]:
        raise ValueError("Freeze or protocol changed")
    for name,sha in ev["files"].items():
        if file_digest(evaluation/name)!=sha:
            raise ValueError("Changed evaluation artifact "+name)
    bundle=load_inputs(stamp)
    panels=bundle["panels"]
    new=set(panels["new_sources"])
    if len(new)!=200 or len(set(bundle["excluded"]))!=600 or new.intersection(map(str,bundle["excluded"])) or len(set(panels["original"]))!=200:
        raise ValueError("Panel overlap or unexpected size")
    for f in bundle["features"].values():
        if sorted(v["position"] for v in f.values()) != list(range(1,len(f)+1)):
            raise ValueError("Noncontiguous article link order")
    val=read(stamp/"validation.json.gz")
    if set(val)-set(panels["original"]):
        raise ValueError("Validation included held-back sources")
    selected,trials=choose(bundle["features"],panels["original"],val)
    if selected!=info["selected"] or predict(bundle["features"],selected)!=bundle["ranks"]:
        raise ValueError("Validation or prediction replay differs")
    audits=read(evaluation/"audits.json")
    if set(audits)!=set(TESTS) or set(bundle["features"])!=set(panels["original"])|new:
        raise ValueError("Missing periods or sources")
    for a in [info["validation_audit"]]+[v["audit"] for v in audits.values()]:
        if a["input_sha256"]!=read(CATALOG)[a["file"]]["sha256"]:
            raise ValueError("Label source mismatch")
    if any(v["read_ns"]<=info["frozen_at_ns"] for v in audits.values()):
        raise ValueError("Evaluation chronology violated")
    labels=read(evaluation/"labels.json.gz")
    if set(labels)!=set(TESTS) or any(set(period)-set(bundle["features"]) for period in labels.values()):
        raise ValueError("Unexpected evaluation periods or sources")
    results=summarize({**bundle,"labels":labels})
    with TemporaryDirectory() as tmp:
        temp=Path(tmp)
        save_table(temp/"validation_trials.csv",trials)
        if file_digest(temp/"validation_trials.csv")!=info["files"]["validation_trials.csv"]:
            raise ValueError("Validation table replay mismatch")
        for name,rows in results.items():
            if name=="examples":
                if json.loads(json.dumps(rows))!=read(evaluation/"examples.json.gz"):
                    raise ValueError("Example replay mismatch")
            else:
                p=temp/(name+".csv")
                save_table(p,rows)
                if file_digest(p)!=ev["files"][p.name]:
                    raise ValueError(f"Metric replay mismatch in {name}")
    return dict(queries=sum(map(len,panels.values())),models=len(MODELS),scopes=len(SCOPES),months=list(TESTS),
        checked_source_model_scope_months=len(bundle["features"])*len(MODELS)*len(SCOPES)*len(TESTS))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=["run","verify"])
    p.add_argument("--prepared",type=Path,default=PREPARED)
    p.add_argument("--data",type=Path,default=DATA)
    p.add_argument("--raw",type=Path,default=RAW)
    p.add_argument("--output",type=Path,default=OUTPUT)
    p.add_argument("--work",type=Path,default=Path("results/viwiki-2026/expansion"))
    a=p.parse_args()
    if a.stage=="run":
        run(a.prepared,a.raw,a.data,a.output,a.work)
    print(json.dumps(verify(a.output),indent=2))
