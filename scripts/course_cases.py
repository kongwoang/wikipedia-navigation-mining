"""Extract two post-hoc illustrations from the zero-history stratum."""
import duckdb
import numpy as np

from wikinav.course_predict import verify
from wikinav.course_walks import REPORT, OUT, adjacency
from wikinav.full_crawl import GRAPH, check, table
from wikinav.full_evaluate import load
from wikinav.full_predict import labels, load_graph


def extract():
    verify()
    g = load_graph()
    a = adjacency(g)
    at = a.T.tocsr()
    p = load()
    with np.load(OUT / 'orders.npz') as z:
        p.update(dict(z))
    truth, _ = labels('2026-07',p['src'])
    rows = []
    for source in (2460550,19748827):
        i, = np.flatnonzero(p['src']==source)
        check(p['stratum'][i]=='zero', 'Unexpected stratum')
        (target, clicks), = truth[source].items()
        target = int(target)
        with duckdb.connect() as db:
            titles = dict(db.execute('SELECT page_id,title FROM read_parquet(?) WHERE page_id IN (?,?)',
                                     [str(GRAPH/'pages.parquet'),source,target]).fetchall())
        u,v = np.searchsorted(g['ids'],[source,target])
        parents = at[u].indices
        incoming = np.intersect1d(a[v].indices,parents)
        outgoing = np.intersect1d(a[u].indices,at[v].indices) if a[v,u] else []
        sl = slice(*p['ptr'][i:i+2])
        row = dict(source=source,title=titles[source],target=target,destination=titles[target],
                   clicks=clicks,candidates=sl.stop-sl.start,pair=int(a[v,u]),
                   rooted_triangles=len(incoming)+len(outgoing))
        for model in ['cycle3','count_position','n2v_static','hits_root','hits_global','count']:
            rank, = np.flatnonzero(p['dst'][p[model][sl]]==target)
            row[model] = int(rank+1)
        rows.append(row)
    table(REPORT/'cases.csv',rows)


if __name__ == '__main__':
    extract()
