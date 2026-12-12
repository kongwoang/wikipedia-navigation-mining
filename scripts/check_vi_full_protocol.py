"""Independently check the v1 frame and run a small training-only local PPR feasibility test."""
import tomllib

import duckdb
import numpy as np
from scipy.sparse import csr_matrix

from freeze_vi_full import CONFIG, CORE, FULL, PANEL, require
from wikinav.sparse_models import normalize, solve_ppr


def run(db):
    plan = tomllib.loads(CONFIG.read_text())
    r, p = plan["ranking"], plan["panels"]
    db.execute("SET threads=4")
    db.execute("SET memory_limit='2GB'")
    for name,path in [('panel',PANEL/'sources.csv'),('starts',PANEL/'starts.csv'),('prior',CORE)]:
        db.execute(f"CREATE TEMP TABLE {name} AS SELECT * FROM read_csv_auto(?)",[str(path)])
    db.execute("CREATE TEMP TABLE catalog AS SELECT * FROM read_parquet(?)",[str(FULL/'sources.parquet')])
    db.execute(f"CREATE TEMP VIEW edges AS SELECT s,t FROM '{FULL}/links.parquet'")
    expected = sum(p['dev'])+sum(p['evaluation'])
    require(db.sql("""SELECT count(*), count(DISTINCT page_id),count(id)
        FROM panel LEFT JOIN prior ON page_id=id""").fetchone()==(expected,expected,0),"Overlap with core")
    db.execute("CREATE TEMP TABLE sizes(stratum VARCHAR, dev INT, evaluation INT)")
    db.executemany("INSERT INTO sizes VALUES (?,?,?)",list(zip(p['names'],p['dev'],p['evaluation'])))
    ok = db.execute("""WITH eligible AS (
        SELECT page_id,CASE WHEN train_clicks=0 THEN 'zero' WHEN train_clicks<100 THEN 'low'
            WHEN train_clicks<1000 THEN 'medium' ELSE 'high' END AS stratum, out_degree, train_clicks
        FROM catalog ANTI JOIN prior ON page_id=id WHERE out_degree BETWEEN 5 AND 500
        ), ordered AS (
        SELECT *,row_number() OVER (PARTITION BY stratum ORDER BY
            sha256('vi-full-v1:sources:'||page_id::varchar),page_id) AS pos,
            count(*) OVER (PARTITION BY stratum) AS population FROM eligible)
        SELECT count(*) FROM ordered JOIN panel USING(page_id,stratum,population,out_degree,train_clicks)
            JOIN sizes USING(stratum)
        WHERE (split='dev' AND pos<=dev AND sample_size=dev)
           OR (split='evaluation' AND pos>dev AND pos<=dev+evaluation AND sample_size=evaluation)""").fetchone()[0]
    require(ok == expected, "Panel SQL mismatch")
    roots = db.sql("""SELECT seed,count(DISTINCT page_id) FROM starts JOIN catalog USING(page_id)
        GROUP BY seed ORDER BY seed""").fetchall()
    require(roots == [(s, plan['crawl']['starts']) for s in plan['crawl']['seeds']], "Start catalog mismatch")
    print("Verified panel membership, weights and start IDs")
    db.execute("""CREATE TEMP TABLE pilot AS SELECT page_id,split,stratum,out_degree FROM panel
        QUALIFY row_number() OVER (PARTITION BY split,stratum ORDER BY page_id)<=16 OR
                row_number() OVER (PARTITION BY split,stratum ORDER BY out_degree DESC,page_id)=1""")
    db.execute("""CREATE TEMP TABLE local_nodes AS
        SELECT page_id AS u, page_id AS v FROM pilot UNION ALL
        SELECT s,t FROM edges JOIN pilot ON s=page_id""")
    induced = db.sql("""SELECT a.u, e.s,e.t FROM local_nodes a JOIN edges e ON e.s=a.v
        JOIN local_nodes b ON a.u=b.u AND b.v=e.t ORDER BY a.u,e.s,e.t""").fetchall()
    local = {}
    for u,s,t in induced:
        local.setdefault(u, []).append((s,t))
    results=[]
    for u,split,level,degree in db.sql("SELECT * FROM pilot ORDER BY page_id").fetchall():
        destinations = sorted(t for s,t in local[u] if s==u)
        require(len(set(destinations))==len(destinations)==degree, 'Candidate degree mismatch')
        index = {v:i for i,v in enumerate([u,*destinations])}
        a,b = zip(*[(index[s],index[t]) for s,t in local[u]])
        g = csr_matrix((np.ones(len(a)),(a,b)),shape=(degree+1,degree+1))
        scores,diag = solve_ppr(normalize(g),0,damping=r['ppr_continue'],
                               tolerance=r['ppr_tolerance'],max_iterations=r['ppr_max_iter'])
        require(scores[1:].min()>0 and diag['residual']<=r['ppr_tolerance'], 'Local solver failure')
        results.append((u,split,level,degree,g.nnz,diag['iterations'],diag['residual']))
    print('Local graphs checked:',len(results),'maximum degree:',max(x[3] for x in results),
          'max iterations:',max(x[5] for x in results),'max residual:',max(x[6] for x in results))


if __name__ == '__main__':
    with duckdb.connect() as connection:
        run(connection)
