"""Prepare the May 2026 viwiki hyperlink snapshot and the original ranking protocol."""
import argparse
import bz2
from collections import Counter
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
import shutil
import xml.etree.ElementTree as ET

from .crawl import title_key, USER_AGENT
from .redirects import resolve_targets
from .study_data import clickstream_path, connection, literal, prepare_sample, scalar, study_config
from .utils import file_digest, write_json
from .vi_export import source_links


ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "docs/evidence/acquisition-viwiki-2026.json"
RAW = Path("data/raw/viwiki-benchmark-2026")
PREPARED = Path("data/processed/viwiki-benchmark-2026")
CONFIG = Path("configs/study-vi.toml")
CORPUS = Path("data/corpora/viwiki-10000")
ARCHIVE = "viwiki-20260501-pages-articles-multistream.xml.bz2"


def verify_file(path, spec):
    algorithm = "sha1" if "sha1" in spec else "sha256"
    with path.open("rb") as f:
        checksum = hashlib.file_digest(f, algorithm).hexdigest()
    if path.stat().st_size != spec["bytes"] or checksum != spec[algorithm]:
        raise ValueError(f"Source checksum or length mismatch: {path.name}")


def acquire(raw):
    raw.mkdir(parents=True, exist_ok=True)
    for name, spec in json.loads(CATALOG.read_text()).items():
        dest = raw / name
        if dest.exists():
            verify_file(dest, spec)
            continue
        temp = raw / (name + ".part")
        if not temp.exists() or temp.stat().st_size != spec["bytes"]:
            with urlopen(Request(spec["url"], headers={"User-Agent": USER_AGENT}), timeout=120) as response, temp.open("wb") as f:
                shutil.copyfileobj(response, f, length=1024*1024)
        verify_file(temp, spec)
        temp.rename(dest)


def extract_archive(archive, cohort, folder, snapshot):
    ns = "{http://www.mediawiki.org/xml/export-0.11/}"
    inventory_path = folder / "archive_inventory.csv"
    links_path = folder / "archive_links.csv"
    selected, redirects, unavailable = [], [], []
    cutoff = (date.fromisoformat(snapshot) + timedelta(days=1)).isoformat()
    with bz2.open(archive) as stream, inventory_path.open("x", newline="") as inv, links_path.open("x", newline="") as links:
        inventory, edges = csv.writer(inv), csv.writer(links)
        inventory.writerow(["id", "title", "redirect", "in_cohort"])
        edges.writerow(["s", "target_title"])
        it = ET.iterparse(stream, events=("start", "end"))
        _, root = next(it)
        if root.tag != ns + "mediawiki":
            raise ValueError("Unexpected dump format")
        for event, element in it:
            if event != "end" or element.tag != ns + "page":
                continue
            if element.findtext(ns + "ns") == "0":
                pid = int(element.findtext(ns + "id"))
                title = title_key(element.findtext(ns + "title"))
                redirect = element.find(ns + "redirect")
                target = title_key(redirect.attrib["title"].split("#", 1)[0]) if redirect is not None else None
                inventory.writerow([pid, title, target if target or redirect is None else "#INVALID", pid in cohort])
                if pid in cohort:
                    if redirect is not None:
                        redirects.append(pid)
                    else:
                        rev = element.find(ns + "revision")
                        source = rev.findtext(ns + "text")
                        stamp = rev.findtext(ns + "timestamp")
                        if not stamp or stamp[:10] >= cutoff:
                            raise ValueError(f"Revision after archival cutoff: {pid}")
                        if rev.findtext(ns + "model") == "wikitext" and source:
                            # Historical namespace-0 inventory filters namespace and interwiki titles at join time.
                            edges.writerows((pid, t) for t in source_links(source, set()))
                            selected.append((pid, title, int(rev.findtext(ns + "id")), stamp))
                        else:
                            unavailable.append(pid)
            root.clear()
    with (folder / "historical_cohort.csv").open("x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "title", "revision", "timestamp"])
        w.writerows(sorted(selected))
    matched = {r[0] for r in selected} | set(redirects) | set(unavailable)
    return dict(requested=len(cohort), retained=len(selected), redirects=sorted(redirects),
                unavailable=sorted(unavailable), absent=sorted(cohort - matched),
                latest_retained_revision=max(r[3] for r in selected))


def build(raw, cohort_path, output, config):
    c = study_config(config)
    catalog = json.loads(CATALOG.read_text())
    inputs = [ARCHIVE, *(clickstream_path(raw, c, m).name for m in c["train_months"])]
    for name in inputs:
        verify_file(raw / name, catalog[name])
    if file_digest(cohort_path / "pages.csv") != json.loads((cohort_path / "manifest.json").read_text())["files"]["pages.csv"]["sha256"]:
        raise ValueError("Corpus index differs from manifest")
    with (cohort_path / "pages.csv").open() as stream:
        cohort = {int(row["page_id"]) for row in csv.DictReader(stream)}
    print("Extracting archival revisions and titles", flush=True)
    evidence = extract_archive(raw / ARCHIVE, cohort, output, c["snapshot"])
    print("Resolving archival titles and preparing training queries", evidence["retained"], flush=True)
    con = connection(output / "study.duckdb")
    def read_csv(name, columns):
        return f"read_csv({literal(output / name)},header=true,columns={columns},delim=',',quote='\"',escape='\"')"
    inventory = read_csv("archive_inventory.csv", "{'id':'BIGINT','title':'VARCHAR','redirect':'VARCHAR','in_cohort':'BOOLEAN'}")
    con.execute(f"CREATE TABLE inventory AS SELECT * FROM {inventory}")
    if scalar(con, "SELECT count(*)-count(DISTINCT id) FROM inventory"):
        raise ValueError("Duplicate historical page ID")
    con.execute("CREATE TABLE unique_titles AS SELECT title,min(id) id FROM inventory GROUP BY title HAVING count(*)=1")
    redirects = dict(con.execute("""SELECT a.id,coalesce(b.id,c.id) FROM inventory a
        LEFT JOIN unique_titles b ON a.redirect=b.title
        LEFT JOIN unique_titles c ON concat(upper(substr(a.redirect,1,1)),substr(a.redirect,2))=c.title
        WHERE a.redirect IS NOT NULL""").fetchall())
    resolved, statuses = resolve_targets(redirects)
    with (output / "resolution.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "terminal"])
        writer.writerows(resolved.items())
    mapping = read_csv("resolution.csv", "{'id':'BIGINT','terminal':'BIGINT'}")
    con.execute(f"""CREATE TABLE pages AS SELECT i.id,i.title,CASE WHEN r.id IS NULL THEN i.id ELSE r.terminal END canonical
        FROM inventory i LEFT JOIN {mapping} r ON r.id=i.id""")
    con.execute("CREATE TABLE titlemap AS SELECT u.title,p.canonical FROM unique_titles u JOIN pages p USING(id) WHERE p.canonical IS NOT NULL")
    historical = read_csv("historical_cohort.csv", "{'id':'BIGINT','title':'VARCHAR','revision':'BIGINT','timestamp':'VARCHAR'}")
    con.execute(f"CREATE TABLE cohort AS SELECT * FROM {historical}")
    links = read_csv("archive_links.csv", "{'s':'BIGINT','target_title':'VARCHAR'}")
    con.execute(f"""CREATE TABLE h AS SELECT DISTINCT l.s,m.canonical t FROM {links} l
        JOIN titlemap m ON l.target_title=m.title JOIN cohort c ON m.canonical=c.id WHERE l.s!=m.canonical""")
    audits, n, m = prepare_sample(con, raw, output, c)
    full = dict(canonical_cohort=evidence["retained"], h_unique_edges=scalar(con, "SELECT count(*) FROM h"),
                sample_nodes=n, sample_edges=m, queries=scalar(con, "SELECT count(*) FROM queries"),
                sample_outgoing_full_edges=scalar(con, "SELECT count(*) FROM h JOIN sample_nodes ON s=id"),
                query_pool_by_stratum=con.execute("SELECT stratum,count(*) FROM query_pool GROUP BY stratum ORDER BY stratum").fetchall(),
                query_sample_by_stratum=con.execute("SELECT stratum,count(*) FROM queries GROUP BY stratum ORDER BY stratum").fetchall())
    con.execute("CHECKPOINT")
    con.close()
    result = dict(protocol=c, config_sha256=file_digest(config), archival_cohort=evidence, full=full,
                  scope="Retrospective December viwiki cohort; May historical within-corpus graph; query outgoing closure.",
                  training_audits=audits, redirects=dict(Counter(statuses.values())),
                  inputs={name:catalog[name] for name in inputs}, corpus_index_sha256=file_digest(cohort_path / "pages.csv"),
                  preparation_code={p.name:file_digest(p) for p in [Path(__file__), Path(__file__).with_name("vi_export.py")]},
                  artifacts={p.name:file_digest(p) for p in output.glob("*.parquet")})
    write_json(output / "manifest.json", result)


def prepare(raw, corpus, output, config):
    if output.exists():
        raise FileExistsError(f"Choose a fresh preparation output: {output}")
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "prepared"
        staged.mkdir()
        build(raw, corpus, staged, config)
        staged.rename(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["acquire", "prepare"])
    p.add_argument("--raw", type=Path, default=RAW)
    p.add_argument("--corpus", type=Path, default=CORPUS)
    p.add_argument("--output", type=Path, default=PREPARED)
    p.add_argument("--config", type=Path, default=CONFIG)
    a = p.parse_args()
    if a.stage == "acquire":
        acquire(a.raw)
    else:
        prepare(a.raw, a.corpus, a.output, a.config)
