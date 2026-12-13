# Reproducing the study

Start in a fresh checkout on macOS or Linux. The repository includes article IDs, aggregate results and saved rankings. Download the replay bundle only to rescore predictions or repeat the full simulation.

## Check the published files

~~~sh
git clone --branch viwiki --depth 1 https://github.com/kongwoang/wikipedia-navigation-mining.git
cd wikipedia-navigation-mining
make check
make budget ARGS="--mode open --target 95 --month 2026-07"
~~~

These commands use Python 3.11 or newer and the standard library. The first check restores two archived protocol inputs under docs, verifies their original hashes and refuses to replace local edits. The budget command reads all ten runs at each checkpoint. Its output gives the mean crossing, the crossing shared by every start and mean retention at 100,000 visits.

## Install the study dependencies

The numerical replay was tested with Python 3.13. The Gensim source build needs a local C compiler. Use a separate environment for the project.

~~~sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-study.lock -r requirements-vi-corpus.lock
python scripts/install_gensim_fix.py
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
make test
make example
python scripts/plot_budget.py
~~~

The example checks the eight synthetic articles against the worked calculations, including individual walk seeds and the held-out ranking. The figure command reads the raw July runs.

## Restore the verified replay inputs

The [316 MiB bundle](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/v1.0.0/vi-full-v1-replay.tar.gz) contains 86 files, including the static graph, title index, Clickstream files, saved crawl orders and predictions. It expands to 490,948,712 bytes. The original tagged PDF has its own checksum. This step checks only the replay archive.

~~~sh
set -e
mkdir -p .cache/replay
curl -fL https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/v1.0.0/vi-full-v1-replay.tar.gz -o .cache/replay/vi-full-v1-replay.tar.gz
grep '  vi-full-v1-replay.tar.gz$' data/versions/vi-full-v1/SHA256SUMS | (cd .cache/replay && shasum -a 256 -c -)
tar -xzf .cache/replay/vi-full-v1-replay.tar.gz
python scripts/verify_release.py --data
make replay
~~~

The replay uses a new directory under .cache and compares six CSVs byte-for-byte against the stored digests. These tables contain rankings, paired contrasts, crawl outcomes, curves, loss components and overlap. A timing difference has no effect on their checksums.

## Check additional algorithms and new sources

Use the same environment and restored inputs.

~~~sh
mkdir -p results/vi-course-v2
cp -n reports/viwiki-2026/course-v2/orders.npz reports/viwiki-2026/course-v2/seal.json results/vi-course-v2/
python scripts/verify_course.py
python scripts/review_lock.py verify
python scripts/review_inference.py november
~~~

The independent scorer compares 492,206 scalar results. The last command evaluates the seven frozen rankings on the separate November draw. Rebuilding the combined graph requires additional May SQL files. The [extended build guide](../reports/final_report_original_template/BUILD.md#union-and-source-holdout) covers those inputs and the revision audit.

## Build the short report

With a full TeX Live installation, run **make report**. The [LaTeX source](../reports/submission/tex/) includes the figures, logo and generated example. No data download is needed. The [long technical report](../reports/final_report_original_template/BUILD.md) has its own source and figure scripts.
