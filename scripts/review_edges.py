"""Compare missing links with two same-dump SQL tables and dated article revisions.

Download viwiki-20260501-{linktarget,pagelinks}.sql.gz from
https://dumps.wikimedia.org/viwiki/20260501/ to .cache/revision/ first.
No dump statements are executed. HTML is a live rendering of an old revision.
"""
import argparse
from collections import Counter
import gzip
import hashlib
from html.parser import HTMLParser
import re
import time
import unicodedata
from urllib.parse import unquote
from urllib.request import Request, urlopen

import duckdb
import numpy as np

from wikinav.crawl import USER_AGENT
from wikinav.full_crawl import GRAPH, ROOT, TRAIN, check, table
from wikinav.evaluation import evaluate_source
from wikinav.full_evaluate import DISC, Scoring, load, ranking, weighted
from wikinav.full_predict import labels, lookup, load_graph, order, verify_seal
from wikinav.vi_study import PREPARED

DEST = ROOT/"reports/final_report_original_template/tables/followup"
CACHE = ROOT/".cache/revision"
SHA1 = {"linktarget":"24c78fbc548c4dd95748b12fd45ea8399bb11f68",
        "pagelinks":"00b4267adb6e78e4a9c562542c41797110b87ebe"}


def values(name):
    f = CACHE/f"viwiki-20260501-{name}.sql.gz"
    with f.open("rb") as data:
        check(hashlib.file_digest(data,"sha1").hexdigest()==SHA1[name],name+" checksum")
    with gzip.open(f) as data:
        for line in data:
            if line.startswith(b"INSERT INTO "):
                yield line.split(b" VALUES ",1)[1].rstrip(b";\n")


def normalize(title):
    return unicodedata.normalize("NFC", title.replace("_"," "))


def sql_hits(names, needed, sources):
    target = np.zeros(10641599, dtype=np.int32)  # AUTO_INCREMENT in this dump
    pattern = re.compile(rb"\((\d+),(-?\d+),'((?:[^'\\]|\\.)*)'\)")
    for line in values("linktarget"):
        offset = 0
        for match in pattern.finditer(line):
            check(match.start()==offset,"Unparsed title")
            offset = match.end()+1
            if match[2] == b"0":
                raw = re.sub(rb"\\(.)",rb"\1",match[3]).decode()
                target[int(match[1])] = names.get(normalize(raw),0) or 0
        check(offset==len(line)+1,"Title suffix")
    ids = np.array(sorted((s<<32)+t for s,t in needed),dtype=np.int64)
    found = np.zeros(len(ids),dtype=bool)
    panel = np.zeros(int(max(sources))+1,dtype=bool)
    panel[sources] = True
    keys = []
    for line in values("pagelinks"):
        data = line.translate(None,b"()").decode("ascii")
        triples = np.fromstring(data,sep=",",dtype=np.int64).reshape(-1,3)
        check(len(triples)==line.count(b"("),"Truncated pagelinks")
        s,ns,idx = triples.T
        t = target[idx]
        keep = (ns==0)&(t>0)&(s!=t)
        key = (s[keep]<<32)+t[keep]
        src = s[keep]
        mask = src < len(panel)
        keys.append(key[mask][panel[src[mask]]])
        if len(ids):
            i = np.minimum(np.searchsorted(ids,key),len(ids)-1)
            found[i[ids[i]==key]] = True
    return {pair for pair,yes in zip(sorted(needed),found) if yes},np.unique(np.concatenate(keys))


class Anchors(HTMLParser):
    def __init__(self,rev):
        super().__init__()
        self.rev,self.verified,self.titles = rev,False,set()

    def handle_starttag(self,tag,attrs):
        attr = dict(attrs)
        if tag=="html":
            self.verified = attr.get("about","").endswith("/revision/"+str(self.rev))
        if tag=="a":
            link = attr.get("href") or ""
            for prefix in ("./","/wiki/","https://vi.wikipedia.org/wiki/","//vi.wikipedia.org/wiki/"):
                if link.startswith(prefix):
                    path = link[len(prefix):].split("#",1)[0].split("?",1)[0]
                    self.titles.add(normalize(unquote(path)))
                    break


def html_checks(db,names,missing):
    totals = Counter()
    for (s,t),n in missing.items():
        totals[s] += n
    rows = []
    for s in sorted(totals,key=lambda u:(-totals[u],u))[:10]:
        rev, = db.execute("SELECT revision_id FROM read_parquet(?) WHERE page_id=?",
                          [str(GRAPH/"pages.parquet"),s]).fetchone()
        f = CACHE/f"{rev}.html"
        if not f.exists():
            time.sleep(1.1)
            url = f"https://vi.wikipedia.org/w/rest.php/v1/revision/{rev}/html"
            with urlopen(Request(url,headers={"User-Agent":USER_AGENT}),timeout=45) as reply:
                raw = reply.read()
        else:
            raw = f.read_bytes()
        parser = Anchors(rev)
        parser.feed(raw.decode("utf-8"))
        parser.close()
        check(parser.verified,"Wrong revision")
        if not f.exists():
            f.write_bytes(raw)
        targets = {names.get(x) for x in parser.titles}
        pairs = {t:n for (u,t),n in missing.items() if s==u}
        rows.append(dict(source=s,revision=rev,sha256=hashlib.sha256(raw).hexdigest(),
                         pairs=len(pairs),mass=totals[s],found=len(targets & pairs.keys()),
                         recovered=sum(n for t,n in pairs.items() if t in targets)))
        print(rows[-1],flush=True)
    table(DEST/"revisions.csv",rows)


def compare(names,missing):
    verify_seal()
    p,g = load(),load_graph()
    src = p["src"]
    hits,keys = sql_hits(names,missing,src)
    train = lookup(g,src)
    bounds = np.searchsorted(keys,np.column_stack((src,src+1)).astype(np.int64)<<32)
    # Construct and rank all rows before reading monthly labels. No degree filter on the union.
    rankings = []
    for i,u in enumerate(src.tolist()):
        lo,hi = bounds[i]
        extra = (keys[lo:hi] & 0xffffffff).tolist()
        sl = slice(*p["ptr"][i:i+2])
        static = set(p["dst"][sl].tolist())
        union = sorted(static.union(extra))
        pred = order(str(u),list(map(str,union)),[train.get((u,t),0) for t in union])
        original = list(map(str,p["dst"][p["count"][sl]]))
        check([v for v in pred if int(v) in static]==original,"Count ordering changed")
        rankings.append(pred)
    print("Ranked",sum(map(len,rankings)),"candidates",flush=True)
    rows = [dict(phase="Training",pairs=len(missing),mass=sum(missing.values()),
                 found=len(hits),recovered=sum(missing[k] for k in hits))]
    months = []
    for m in range(7,12):
        month = f"2026-{m:02}"
        obs = labels(month,src)[0]
        sc = Scoring(p,obs,train)
        base = sc.score(ranking(p,p["count"])[sc.indices])
        ndcg = np.zeros(len(src))
        oracle = np.zeros(len(src))
        covered = np.zeros(len(src))
        gap = Counter()
        for i in np.flatnonzero(sc.ok):
            u = src[i]
            static = set(p["dst"][slice(*p["ptr"][i:i+2])])
            pred = rankings[i]
            metric = evaluate_source(str(u),pred,pred[:10],obs[u])
            ndcg[i] = metric.all_metrics["ndcg@10"]
            covered[i] = metric.eligible_pairs/metric.label_pairs
            union = set(pred)
            y = []
            for t,n in obs[u].items():
                if t in union:
                    y.append(n)
                if not t.startswith("oov:") and int(t) not in static:
                    gap["pairs"] += 1
                    gap["mass"] += n
                    if t in union:
                        gap["found"] += 1
                        gap["recovered"] += n
            counts = np.array(sorted(y,reverse=True)[:10])
            oracle[i] = (np.log2(1+counts)*DISC[:len(counts)]).sum()/sc.idcg[i]
        rows.append(dict(phase=month,**gap))
        check(np.all(oracle+1e-12>=base["ceiling"]) and np.max(oracle)<1+1e-12,"Oracle bounds")
        check(np.all(ndcg<=oracle+1e-12),"Count exceeds ceiling")
        w = sc.w*sc.ok
        check(abs(weighted(base["neligible"]/sc.per_pair, w*sc.pairs) -
                  sc.summary(base,np.ones(len(src),bool))["pair_coverage"]) < 1e-12, "Coverage denominator")
        d = ndcg-base["ndcg"]
        months.append(dict(month=month,candidates=sum(map(len,rankings)),
                 static=weighted(base["ceiling"],w),union=weighted(oracle,w),
                 improved=int((oracle>base["ceiling"]+1e-12).sum()),
                 coverage=weighted(covered,w*sc.pairs),count=weighted(base["ndcg"],w),
                 expanded=weighted(ndcg,w),wins=int((d>1e-12).sum()),losses=int((d< -1e-12).sum()),
                 cold=weighted(ndcg,w*(p["stratum"]=="zero"))))
        print(rows[-1],months[-1],flush=True)
    table(DEST/"sql_links.csv",rows)
    table(DEST/"sql_ceiling.csv",months)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html",action="store_true",help="audit ten REST revisions instead of SQL")
    args = ap.parse_args()
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    with duckdb.connect(str(PREPARED/"study.duckdb"), read_only=True) as db:
        names = dict(db.sql("select title,canonical from titlemap").fetchall())
        missing = {(s,t):n for s,t,n in db.execute(
          "select s,t,sum(n) from read_parquet(?) a anti join read_parquet(?) b on a.s=b.s and a.t=b.t group by 1,2",
          [str(TRAIN),str(GRAPH/"links.parquet")]).fetchall()}
        check(len(missing)==35926 and sum(missing.values())==2647518,"Training ledger")
        if args.html:
            html_checks(db,names,missing)
        else:
            compare(names,missing)


if __name__=="__main__":
    main()
