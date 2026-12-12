"""Run vi-full-v1 from verified inputs in a new directory and compare all six tables."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verify_release import ROOT, RUN, digest, read, replay_files, verify_source


def rebuild():
    verify_source()
    paths = replay_files()
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="vi-full-v1-", dir=cache))
    print(f"Rebuilding in {dest}", flush=True)
    # Copy inputs only. The new run creates its own traversal, predictions and seal.
    for directory in ("src/wikinav", "reports/viwiki-2026/research/frozen-v1"):
        shutil.copytree(ROOT / directory, dest / directory,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    inputs = [p for p in paths if p.is_relative_to(ROOT / "data")]
    for name in ("configs/vi-full-v1.toml", "docs/VIWIKI_FULL_PROTOCOL.md",
                 "docs/evidence/acquisition-viwiki-2026.json",
                 "reports/viwiki-2026/expansion/frozen/sources.json",
                 "reports/viwiki-2026/research/summary.json",
                 "scripts/freeze_vi_full.py", "scripts/verify_vi_full_results.py"):
        inputs.append(ROOT / name)
    for path in inputs:
        target = dest / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    env = dict(os.environ, PYTHONPATH=str(dest / "src"), OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1")
    for args in (["scripts/freeze_vi_full.py", "verify"], ["-m", "wikinav.full_crawl"],
                 ["-m", "wikinav.full_predict"], ["-m", "wikinav.full_evaluate"],
                 ["scripts/verify_vi_full_results.py"]):
        subprocess.run([sys.executable, *args], cwd=dest, env=env, check=True)
    output = dest / RUN.relative_to(ROOT)
    mismatches = []
    for name, expected in read(RUN / "evaluation.json")["tables"].items():
        path = output / f"{name}.csv"
        if digest(path) != expected:
            mismatches.append(path.name)
        else:
            print(f"OK {path.name}")
    if mismatches:
        raise SystemExit(f"Different CSV bytes in {output} — inspect {', '.join(mismatches)}")
    print(f"All tables match. Results in {output}")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    rebuild()
