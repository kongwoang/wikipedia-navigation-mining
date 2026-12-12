"""Cross-check exported aggregates by SQL using the original training database."""
import csv
import json

from vi_full_eda import CORE, FULL, OUT, audit_inputs, check
import duckdb


def row(name, **filters):
    with (OUT/f"{name}.csv").open() as f:
        result, = [r for r in csv.DictReader(f) if all(r[k]==v for k,v in filters.items())]
        return result


def compare(db, record, keys, query):
    data = db.execute(query).fetchone()
    expected = tuple(int(record[k]) for k in keys.split())
    check(data == expected, f"{keys}: {data} vs {expected}")
    print(keys, data)


def main():
    report = json.loads((OUT/"summary.json").read_text())
    check(report["inputs"]==audit_inputs(), "Input checksum mismatch")
    stats = report['stats']
    with duckdb.connect(str(CORE/'study.duckdb'), read_only=True) as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='3GB'")
        db.execute(f"CREATE TEMP VIEW links AS SELECT * FROM '{FULL}/links.parquet'")
        compare(db,stats,'train_pairs train_clicks linked_pairs linked_clicks',"""
            SELECT count(*),sum(n),count(g.s),sum(n) FILTER (WHERE g.t IS NOT NULL)
            FROM train c LEFT JOIN links g USING(s,t)""")
        compare(db,row("coverage",sources="core",destinations="core"),
                "pairs clicks linked_clicks lost_boundary absent_full","""
            SELECT count(*),sum(n),sum(n) FILTER (WHERE h.s IS NOT NULL),
                   sum(n) FILTER (WHERE g.s IS NOT NULL AND h.s IS NULL),
                   sum(n) FILTER (WHERE g.s IS NULL)
            FROM train c JOIN cohort ON c.s=id
            LEFT JOIN links g ON g.s=c.s AND g.t=c.t LEFT JOIN h ON h.s=c.s AND h.t=c.t""")
        compare(db,stats,'reciprocal',"SELECT count(*) FROM links x JOIN links y ON x.s=y.t AND x.t=y.s")
        compare(db,row("availability",scope="degree_5_500",march_april="0"),"n may_observed","""
            WITH hist AS (SELECT s,sum(n) FILTER (WHERE month<'2026-05') early,
                   sum(n) FILTER (WHERE month='2026-05') later FROM train_monthly GROUP BY s)
            SELECT count(*),count(later) FROM
                (SELECT s FROM links GROUP BY s HAVING count(*) BETWEEN 5 AND 500)
                LEFT JOIN hist USING(s) WHERE early IS NULL""")


if __name__ == "__main__":
    main()
