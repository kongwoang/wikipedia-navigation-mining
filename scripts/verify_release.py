"""Check the IT4868E course tree and optionally package the vi-full-v1 replay."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/final_report_original_template"
STUDY = ROOT / "reports/viwiki-2026"
PANEL = STUDY / "research/frozen-v1"
RUN = STUDY / "full-v1"
WORK = ROOT / "results/vi-full-v1"
PDF = REPORT / "Wikipedia_Navigation_Original_Template.pdf"
SOURCE = REPORT / "Wikipedia_Navigation_Original_Template_Source.zip"
COURSE = STUDY / "course-v2"
OUT = ROOT / ".cache/releases/vi-course-v2"
BUNDLE = "vi-full-v1-replay.tar.gz"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(path, expected):
    check(digest(path) == expected, f"SHA-256 mismatch for {path.relative_to(ROOT)}")


def restore_protocols():
    """Restore the original two hashed research inputs without replacing local edits."""
    plans = {"VIWIKI_FULL_PROTOCOL.md": RUN / "freeze.json",
             "VIWIKI_COURSE_V2.md": COURSE / "seal.json"}
    with zipfile.ZipFile(ROOT / "data/versions/protocols.zip") as archive:
        for name, manifest in plans.items():
            target = ROOT / "docs" / name
            expected = read(manifest)["sha256"][f"docs/{name}"]
            data = archive.read(name)
            check(hashlib.sha256(data).hexdigest() == expected, f"Protocol mismatch: {name}")
            if not target.exists():
                with target.open("xb") as stream:
                    stream.write(data)
            verify(target, expected)


def verify_source():
    restore_protocols()
    panel = read(PANEL / "manifest.json")
    seal = read(RUN / "freeze.json")
    evaluation = read(RUN / "evaluation.json")
    checks = read(RUN / "verification.json")
    verify(RUN / "freeze.json", evaluation["freeze_sha256"])
    verify(ROOT / "src/wikinav/full_evaluate.py", evaluation["evaluator_sha256"])
    verify(ROOT / "scripts/verify_vi_full_results.py", checks["verifier_sha256"])
    check(seal["timestamp"] < evaluation["started"] <= evaluation["finished"], "Timeline")
    for group in (panel["inputs"], seal["sha256"]):
        for name, expected in group.items():
            if not name.startswith(("data/processed/", "results/")):
                verify(ROOT / name, expected)
    for name, expected in panel["outputs"].items():
        verify(PANEL / name, expected)
    for name, expected in evaluation["tables"].items():
        verify(RUN / f"{name}.csv", expected)
    for name, expected in evaluation["scores"].items():
        verify(REPORT / "tables/scores" / name, expected)
    for path in (PANEL / "sources.csv", PANEL / "starts.csv", RUN / "evaluation.json",
                 RUN / "freeze.json", *[RUN / f"{k}.csv" for k in evaluation["tables"]]):
        verify(REPORT / "tables" / path.name, digest(path))

    course = read(COURSE / "evaluation.json")
    for name, expected in course["sha256"].items():
        verify(COURSE / name, expected)
    for name, expected in read(COURSE / "seal.json")["sha256"].items():
        path = ROOT / name
        if name == "results/vi-course-v2/orders.npz":
            path = COURSE / "orders.npz"
        elif name == "results/vi-full-v1/freeze.json":
            path = RUN / "freeze.json"
        verify(path, expected)
    verify(ROOT / "scripts/verify_course.py", read(COURSE / "verification.json")["verifier_sha256"])
    for path in (REPORT / "tables/course").iterdir():
        if path.suffix in {".json", ".csv"}:
            verify(path, digest(COURSE / path.name))
    sums = (COURSE / "SHA256SUMS").read_text().splitlines()
    assets = {line.split()[1]: line.split()[0] for line in sums}
    for path in (PDF, SOURCE):
        verify(path, assets[path.name])
    with PDF.open("rb") as stream:
        check(stream.read(5) == b"%PDF-", "Missing report")
    with zipfile.ZipFile(SOURCE) as archive:
        names = archive.namelist()
        check(len(names) == len(set(names)) and {"main.tex", "BUILD.md"} <= set(names),
              "Invalid source ZIP contents")
        for name in names:
            path = REPORT / name
            check(path.resolve().is_relative_to(REPORT) and path.read_bytes() == archive.read(name),
                  f"Report source mismatch for {name}")
    with (RUN / "ranking.csv").open(encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["scope"] == "all"]
    check(len(rows) == 40 and len(evaluation["scores"]) == 5, "Expected 8 models over 5 months")
    count, = [r for r in rows if r["model"] == "count" and r["month"] == "2026-07"]
    check((count["observed"], count["n"], round(float(count["ndcg"]), 4)) ==
          ("3904", "21000", 0.7012), "July reference changed")
    print(f"OK vi-full-v1 · {len(names)} report files · {len(rows)} model-months · "
          f"{checks['visit_prefixes']} crawl checkpoints")


def replay_files():
    """Select only study inputs and arrays with known digests. Never traverse local caches."""
    evaluation = read(RUN / "evaluation.json")
    files = {ROOT / k: v for k, v in read(STUDY / "research/summary.json")["inputs"].items()}
    for name, expected in read(RUN / "freeze.json")["sha256"].items():
        if name.startswith(("results/vi-full-v1/", "data/processed/")):
            files[ROOT / name] = expected
    files[WORK / "freeze.json"] = evaluation["freeze_sha256"]
    files.update({WORK / k: v for k, v in evaluation["scores"].items()})
    graph = ROOT / "data/processed/viwiki-full-20260501"
    files[graph / "redirects.parquet"] = read(REPORT / "tables/graph_manifest.json")["sha256"]["redirects.parquet"]
    files[ROOT / "data/processed/viwiki-100000/manifest.json"] = (
        "4583398cd45a270a2687f1fe00b9718d399c85f8a4849dbb798097020608db04")
    # The same mapping database is archived in data-viwiki-v1.0.0.
    files[ROOT / "data/processed/viwiki-benchmark-2026/study.duckdb"] = (
        "cff03aa6a3e7b2cb9d454eb4e2e37d39431e8da26bfeee42eedef247cddcc4c4")
    catalog = read(ROOT / "docs/evidence/acquisition-viwiki-2026.json")
    for month in range(3, 12):
        name = f"clickstream-viwiki-2026-{month:02}.tsv.gz"
        files[ROOT / "data/raw/viwiki-benchmark-2026" / name] = catalog[name]["sha256"]
    for path, expected in files.items():
        check(path.resolve() == path and path.is_relative_to(ROOT), f"Unexpected path {path}")
        verify(path, expected)
    print(f"OK replay · {len(files)} files · {sum(p.stat().st_size for p in files):,} bytes")
    return sorted(files)


def package(paths):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / BUNDLE).open("wb") as stream, gzip.GzipFile(
            filename="", mode="wb", fileobj=stream, mtime=0, compresslevel=5) as gz:
        with tarfile.open(mode="w|", fileobj=gz) as archive:
            for path in paths:
                info = tarfile.TarInfo(path.relative_to(ROOT).as_posix())
                info.size = path.stat().st_size
                with path.open("rb") as source:
                    archive.addfile(info, source)
    for path in (PDF, SOURCE):
        shutil.copyfile(path, OUT / path.name)
    sums = "".join(f"{digest(OUT / name)}  {name}\n" for name in (PDF.name, SOURCE.name, BUNDLE))
    (OUT / "SHA256SUMS").write_text(sums, encoding="utf-8")
    print(sums, end="")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", action="store_true", help="also check extracted replay inputs and arrays")
    cli.add_argument("--package", action="store_true", help="build local report assets and vi-full-v1 replay")
    args = cli.parse_args()
    verify_source()
    if args.data or args.package:
        paths = replay_files()
        if args.package:
            package(paths)
