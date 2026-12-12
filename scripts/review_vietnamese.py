"""Check Vietnamese spelling and describe article groups using May wikitext markers."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import re
import unicodedata

import duckdb
import numpy as np

from build_vi_full import read_block, DUMP, SPEC
from wikinav.full_crawl import GRAPH, ROOT, check, table
from wikinav.full_predict import labels, lookup, load_graph, verify_seal
from wikinav.full_evaluate import Scoring, load, ranking, weighted
from wikinav.study_data import click_table
from wikinav.vi_study import PREPARED, RAW, CATALOG, verify_file

DEST = ROOT/"reports/final_report_original_template/tables/followup"
TAGS = {
    "taxonomy": r"(?:automatic taxobox|taxobox|speciesbox|virusbox|bảng phân loại|hộp thông tin loài)",
    "geography": r"(?:infobox (?:settlement|country|city|mountain|island|river)|thông tin đơn vị hành chính|bảng thông tin đơn vị hành chính|infobox đơn vị hành chính|infobox khu dân cư|thông tin khu dân cư|infobox hành chính)",
    "people": r"(?:infobox (?:person|football biography|officeholder|musical artist|scientist|writer|actor|artist|politician)|thông tin nhân vật|thông tin tiểu sử|hộp thông tin nhân vật|thông tin cầu thủ bóng đá|tiểu sử bóng đá)",
}
MATCH = {k:re.compile(r"\{\{\s*"+v+r"\s*(?=[|}])") for k,v in TAGS.items()}


def extract(chunks):
    markers = []
    total = Counter()
    with DUMP.open("rb") as f:
        for start,stop,selected in chunks:
            for page in read_block(f,start,stop):
                if page.findtext("ns") != "0" or page.find("redirect") is not None:
                    continue
                u = int(page.findtext("id"))
                raw = (page.findtext("revision/text") or "").casefold().replace("_"," ")
                tag = next((k for k,m in MATCH.items() if m.search(raw)), "other")
                total[tag] += 1
                if u in selected:
                    markers.append((u,tag))
    return markers,total


def spelling(db):
    # Sensitivity only. Collapsing two placements is unsafe when canonical IDs differ.
    equiv = {}
    for a,b in [("o","a"),("o","e"),("u","y")]:
        for mark in "\u0300\u0301\u0303\u0309\u0323":
            for left in (a,a.upper()):
                equiv[unicodedata.normalize("NFC",left+b+mark)] = unicodedata.normalize("NFC",left+mark+b)
    regex = re.compile("|".join(equiv))
    def fold(s):
        return regex.sub(lambda match:equiv[match[0]],s)
    exact = dict(db.sql("select title,canonical from titlemap").fetchall())
    merged = {}
    for name,idx in exact.items():
        key = fold(name)
        if key in merged and merged[key]!=idx:
            merged[key] = None
        else:
            merged[key] = idx
    manifest = json.loads(CATALOG.read_text())
    rows = []
    for month in ("03","04","05"):
        path = RAW/f"clickstream-viwiki-2026-{month}.tsv.gz"
        verify_file(path,manifest[path.name])
        audit = click_table(db,path,10,"quarantine")
        counts = Counter(unmatched=0,source_only=0,target_only=0,both=0,case_recovered=0,accent_recovered=0)
        for s,t,n,i,j in db.sql("""SELECT prev,curr,n,source,target FROM matched
                    WHERE type='link' AND (source IS NULL OR target IS NULL)""").fetchall():
            counts["unmatched"] += n
            counts["both" if i is None and j is None else "source_only" if i is None else "target_only"] += n
            def probe(x):
                return exact.get(x,x and exact.get(x[0].upper()+x[1:]))
            if all(probe(x) for x in (s,t)):
                counts["case_recovered"] += n
            if all(x in exact or merged.get(fold(x)) for x in (s,t)):
                counts["accent_recovered"] += n
        check(counts["unmatched"] == audit["ledger"]["unmapped"]["mass"],"Ledger mismatch")
        rows.append(dict(month=month,**counts,ambiguous_keys=sum(v is None for v in merged.values())))
    table(DEST/"spelling.csv",rows)
    print(rows,flush=True)


def run():
    verify_seal()
    DEST.mkdir(exist_ok=True)
    with duckdb.connect(str(PREPARED/"study.duckdb"), read_only=True) as db:
        spelling(db)
    verify_file(DUMP,SPEC)
    p,g = load(),load_graph()
    wanted = set(p["src"])
    grouped = defaultdict(set)
    for start,end,u in duckdb.execute("select block_start,block_end,page_id from read_parquet(?)",
                                     [str(GRAPH/"pages.parquet")]).fetchall():
        selected = grouped[start,end]
        if u in wanted:
            selected.add(u)
    chunks = [(a,b,selected) for (a,b),selected in sorted(grouped.items())]
    assignment, whole = {},Counter()
    with ProcessPoolExecutor(max_workers=3) as pool:
        for group,total in pool.map(extract,[chunks[i:i+150] for i in range(0,len(chunks),150)]):
            assignment.update(group)
            whole.update(total)
    check(set(assignment)==wanted and sum(whole.values())==len(g["ids"]), "May article coverage")
    sc = Scoring(p, labels("2026-07",p["src"])[0],lookup(g,p["src"]))
    tag = np.array([assignment[u] for u in p["src"]])
    rows = []
    for k in [*TAGS,"other"]:
        mask = tag==k
        w = mask*sc.w*sc.ok
        scores = {m:weighted(sc.score(ranking(p,p[m])[sc.indices])["ndcg"],w)
                  for m in ("count","count_position","ppr_local")}
        rows.append(dict(group=k,graph=whole[k],panel=int(mask.sum()),observed=int((mask&sc.ok).sum()),
                         weighted_share=w.sum()/(sc.ok*sc.w).sum(),**scores))
    print(rows)
    table(DEST/"topics.csv",rows)


if __name__ == "__main__":
    run()
