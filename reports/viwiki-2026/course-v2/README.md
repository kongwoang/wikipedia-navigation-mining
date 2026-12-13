# Ranking experiments

The [configuration](../../../configs/vi-course-v2.toml) defines the walk, optimization and fusion settings. We evaluated all models on the same ordered candidate rows as the original study.

| Files | Contents |
|---|---|
| [Validation](validation.csv) · [Timing](cost.json) | June grid search and computational cost |
| [Orders](orders.npz) · [Seal](seal.json) | Frozen predictions and digests of their inputs |
| [Ranking](ranking.csv) · [Paired contrasts](paired.csv) | Five monthly evaluations and July paired differences |
| [Holdout](holdout/) | Seven rankings fixed before scoring a separate November sample |
| [Verification](verification.json) | Discrepancy bounds from the independent scorer |

To rescore existing orders, follow the [replay guide](../../../docs/REPRODUCE_V1.md). To retrain, use a fresh restored checkout with the same environment and no existing course orders under results. Run from the project root.

~~~sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m wikinav.course_graph
python -m wikinav.course_walks --workers 2
python -m wikinav.course_predict prepare
python -m wikinav.course_predict seal
python -m wikinav.course_evaluate
python scripts/verify_course.py
~~~

The original protocol treats these comparisons as exploratory. Rebuilding records new timings and a new prediction timestamp.
