# Source guide

The [budget command](budgets.py) reads published results using the standard library. The experiment modules work on dense article indices, compressed sparse adjacency rows and source-level ranking arrays.

| Stage | Where to start | What to inspect |
|---|---|---|
| Parse | [wikitext.py](wikitext.py) · [build_vi_full.py](../../scripts/build_vi_full.py) | Link order, fragment removal, redirect resolution and edge deduplication |
| Sample | [freeze_vi_full.py](../../scripts/freeze_vi_full.py) | Pre-label strata, salted source order and matched starting sets |
| Traverse | [full_crawl.py](full_crawl.py) | How the frontier changes after a visit and how catalog restarts are counted |
| Rank | [full_predict.py](full_predict.py) · [sparse_models.py](sparse_models.py) | Count, priors, local walks and fixed tie order |
| Evaluate | [full_evaluate.py](full_evaluate.py) · [evaluation.py](evaluation.py) | Eligibility masks, weighted means and paired bootstrap draws |
| Compare | [course_graph.py](course_graph.py) · [course_walks.py](course_walks.py) · [course_predict.py](course_predict.py) | Global and rooted authority, cycle credit, walk sampling and rank fusion |
| Replicate | [review_lock.py](../../scripts/review_lock.py) · [review_inference.py](../../scripts/review_inference.py) | Freeze the residual source draw and score its November outcomes |

The original study records the paths and SHA-256 digests of its core modules. Those files keep their original names. The [tests](../../tests/) cover filtering before truncation, dangling nodes, return paths, frontier updates and the first sustained budget threshold.
