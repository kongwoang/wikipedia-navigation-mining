#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONPATH=src
export MPLCONFIGDIR=.cache/matplotlib OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p "$MPLCONFIGDIR"
test -x .venv/bin/python || python3.13 -m venv .venv
py=.venv/bin/python
"$py" -m pip install -r requirements-study.lock -r requirements-vi-corpus.lock
"$py" scripts/install_gensim_fix.py
raw=data/raw/viwiki-benchmark-2026
prepared=data/processed/viwiki-benchmark-2026
work="${WIKINAV_VI_RUN_DIR:-results/viwiki-reproduction}"
report="${WIKINAV_VI_REPORT_DIR:-reports/reproduced/viwiki-2026}"
"$py" -m wikinav.vi_study acquire --raw "$raw"
if ! test -f "$prepared/manifest.json"; then
    "$py" -m wikinav.vi_study prepare --raw "$raw" --output "$prepared"
fi
if ! test -f "$work/main/completion.json"; then
    "$py" -m wikinav.experiment --config configs/study-vi.toml --raw "$raw" --prepared "$prepared" --output "$work/main"
fi
if ! test -f "$report/main/summary.json"; then
    "$py" -m wikinav.analysis --prepared "$prepared" --run "$work/main" --output "$report/main"
fi
if ! test -f "$report/main/bundle_manifest.json"; then
    "$py" -m wikinav.demo --folder "$report/main"
    "$py" -m wikinav.verify_bundle --folder "$report/main" --seal
fi
"$py" -m wikinav.verify_bundle --folder "$report/main"
if ! test -f "$report/mechanism/mechanism_diagnostics.json"; then
    "$py" scripts/diagnose_frozen_predictions.py --bundle "$report/main" --output "$report/mechanism" --plot
fi
"$py" -m wikinav.vi_robustness run --raw "$raw" --prepared "$prepared" --run "$work" --output "$report/extensions"
"$py" -m wikinav.vi_robustness verify --output "$report/extensions"
if ! test -f "$report/robustness/manifest.json"; then
    "$py" scripts/publish_vi_robustness.py --extension "$report/extensions" --prepared "$prepared" --run "$work" --output "$report/robustness"
fi
expanded=data/processed/viwiki-expanded-2026
if ! test -f "$expanded/manifest.json"; then
    "$py" -m wikinav.vi_expansion_data --prepared "$prepared" --raw "$raw" --output "$expanded"
fi
"$py" -m wikinav.vi_expansion run --prepared "$prepared" --data "$expanded" --raw "$raw" --work "$work/expansion" --output "$report/expansion"
if ! test -f "$report/expansion/analysis/verification.json"; then
    "$py" scripts/publish_vi_expansion.py --folder "$report/expansion"
fi
