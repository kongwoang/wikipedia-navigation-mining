"""Summarize frozen candidate expansion results by source history and plot evaluation coverage."""
import argparse
import csv
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from wikinav.evaluation import evaluate_source
from wikinav.experiment import save_table
from wikinav.utils import file_digest,write_json
from wikinav.vi_expansion import OUTPUT,TESTS,load_inputs,verify
from wikinav.vi_robustness import read


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def publish(folder, output):
    replay=verify(folder)
    bundle=load_inputs(folder/"frozen")
    labels=read(folder/"evaluation/labels.json.gz")
    rows=[]
    for panel, sources in bundle["panels"].items():
        for m in TESTS:
            grouped={}
            for s in sources:
                feats=bundle["features"][s]
                mass=sum(f["train"] for f in feats.values())
                group="0" if mass==0 else "1–99" if mass<100 else "100+"
                record=grouped.setdefault(group,dict(queries=0,scores=[]))
                record["queries"]+=1
                if s not in labels[m]:
                    continue
                ndcg={}
                for model in ["markov","click_popularity","click_position","click_shuffled_position"]:
                    rank=bundle["ranks"][s][model]["expanded"]
                    ndcg[model]=evaluate_source(s,list(feats),rank,labels[m][s]).all_metrics["ndcg@10"]
                record["scores"].append(ndcg)
            for group, values in grouped.items():
                obs=values["scores"]
                row=dict(panel=panel,month=m,train_click_mass_on_candidates=group,sources=values["queries"],observable=len(obs))
                for model in ["markov","click_popularity","click_position","click_shuffled_position"]:
                    row[model]=mean(s[model] for s in obs) if obs else None
                rows.append(row)
    save_table(output/"source_history.csv",rows)
    coverage=read_csv(folder/"evaluation/coverage.csv")
    metrics=read_csv(folder/"evaluation/metrics.csv")
    panels=["new_sources","original"]
    def row_value(data,panel,month,scope,metric,model=None):
        row,=[r for r in data if r["panel"]==panel and r["month"]==month and r["scope"]==scope and (model is None or r["model"]==model)]
        return float(row[metric])
    fig,axes=plt.subplots(1,2,figsize=(10.6,4.1),layout="constrained")
    xs=np.arange(4)
    ticks=["Nguồn mới\nTháng 7","Nguồn mới\nTháng 8","Nguồn gốc\nTháng 7","Nguồn gốc\nTháng 8"]
    for ax,(tab,key,model,title) in zip(axes,[(coverage,"click_coverage",None,"Tỷ lệ lượt chuyển có đích trong ứng viên"),
             (metrics,"macro_ndcg","markov","Full macro NDCG@10 của Markov")]):
        for i,(scope,label,color) in enumerate([("core","Trong tập ban đầu","#93aec0"),("expanded","Mọi đích liên kết trực tiếp","#08766f")]):
            vals=[row_value(tab,p,m,scope,key,model) for p in panels for m in TESTS]
            bars=ax.bar(xs+(i-.5)*.38,vals,.37,label=label,color=color)
            ax.bar_label(bars,labels=[f"{v:.2f}".replace(".",",") for v in vals],padding=2,fontsize=8)
        ax.set(ylim=(0,1.0),xticks=xs,xticklabels=ticks,title=title)
        ax.spines[["top","right"]].set_visible(False)
        ax.tick_params(axis="x",labelsize=9)
    axes[0].legend(loc="upper center",bbox_to_anchor=(1.05,-.2),ncols=2,frameon=False)
    for ext in ("png","svg"):
        fig.savefig(output/("candidate_expansion."+ext),dpi=170,bbox_inches="tight")
    plt.close(fig)
    write_json(output/"verification.json",{**replay,"evaluation_manifest":file_digest(folder/"evaluation/manifest.json"),
            "derived_files":{p.name:file_digest(p) for p in output.iterdir()}})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder",type=Path,default=OUTPUT)
    a=p.parse_args()
    output=a.folder/"analysis"
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=a.folder) as tmp:
        staged=Path(tmp)/"analysis"
        staged.mkdir()
        publish(a.folder,staged)
        staged.rename(output)
