"""Build a complete union CSR for the follow-up. No evaluation labels are read."""
import json

import duckdb
import numpy as np
from scipy.sparse import csr_matrix

from review_edges import sql_hits, SHA1
from wikinav.full_crawl import ROOT, check
from wikinav.full_predict import load_graph, verify_seal
from wikinav.vi_study import PREPARED
from wikinav.utils import file_digest

CACHE = ROOT / ".cache/review2"


def union_graph():
    stored = json.loads((CACHE / "union.json").read_text())
    check(stored["sql"] == SHA1, "Dump inputs changed")
    parts = []
    for name in ("edges", "ptr"):
        path = CACHE / (name + ".npy")
        check(file_digest(path) == stored[name], "Changed union graph")
        parts.append(np.load(path, mmap_mode="r"))
    col, ptr = parts
    return csr_matrix((np.ones(len(col), np.int8), col, ptr), shape=(len(ptr)-1,)*2)


def build():
    verify_seal()
    g = load_graph()
    ids = g["ids"]
    CACHE.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(PREPARED / "study.duckdb"), read_only=True) as db:
        names = dict(db.sql("select title,canonical from titlemap").fetchall())
        _, keys = sql_hits(names, set(), ids)
        del names
    print("Resolved SQL pairs", len(keys), flush=True)
    by_id = np.full(int(ids.max())+1, -1, np.int32)
    by_id[ids] = np.arange(len(ids))
    col = by_id[keys & 0xffffffff]
    check(col.min() >= 0, "Unknown target ID")
    ptr = np.searchsorted(keys, np.r_[ids, ids[-1]+1].astype(np.int64) << 32)
    del keys
    shape = (len(ids),)*2
    sql = csr_matrix((np.ones(len(col), np.int8), col, ptr), shape=shape)
    static = csr_matrix((np.ones(len(g["edges"]), np.int8), g["edges"], g["ptr"]), shape=shape)
    union = sql.maximum(static)
    union.sort_indices()
    check(union.has_canonical_format and not union.diagonal().any(), "Duplicate or self edge")
    record = dict(vertices=len(ids), static=static.nnz, database=sql.nnz, union=union.nnz, sql=SHA1)
    for name, array in (("edges",union.indices), ("ptr",union.indptr)):
        path = CACHE / (name + ".npy")
        np.save(path, array)
        record[name] = file_digest(path)
    print(record)
    (CACHE / "union.json").write_text(json.dumps(record, indent=2)+"\n")


if __name__ == "__main__":
    build()
