# Wikipedia Navigation Mining · IT4868E

The report combines vi-full-v1 and the exploratory IT4868E comparison. It uses the team's original template in main.tex. The cover content is in metadata.tex and its layout is in cover.tex. The report and supplied figures are in English. Extract the archive into an empty directory. Keep the TeX files together and preserve the report_assets and tables directories.

## Compile the report

Use pdfLaTeX with a full TeX Live installation, including the T5 Vietnamese fonts, newpx, extreport, TikZ, algorithm, algpseudocode and xurl. The tested distribution was TeX Live 2026. In Overleaf select main.tex and pdfLaTeX. Locally run the following command three times, allowing the cross-references and lists to settle.

    pdflatex -interaction=nonstopmode -halt-on-error -jobname=Wikipedia_Navigation_Original_Template main.tex

The bibliography is embedded in references.tex. The charts are bundled as vector PDFs. Compiling the document requires neither Python nor internet access.

## Rebuild the statistical figures and inspect the evidence

Use Python 3.11 or newer with NumPy and Matplotlib. The tested versions were NumPy 2.3.5 and Matplotlib 3.11.2. Run from the extracted directory with normal Python assertions enabled.

    python diagnostics.py
    python figures.py

The first command checks the SHA-256 digests for the two sample lists, six evaluation tables and five monthly score files. It also checks the monthly estimates, group contributions and the per-source decomposition for July. It writes panel.csv, contributions.csv and pair_breakdown.csv in tables. The second command regenerates fourteen vector charts. The other nineteen figures are typeset in the chapter files with TikZ and LaTeX. Recompile after changing the figures.

| Evidence in tables/ | Interpretation |
|---|---|
| api_manifest.json, graph_manifest.json, summary.json | December API collection, May graph and March–May training audit |
| coverage.csv, ccdf.csv, cohorts.csv, concentration.csv, correlations.csv | Graph and training diagnostics |
| sources.csv, starts.csv, panel_manifest.json, vi-full-v1.toml | Frozen draw and design |
| selection.json, validation.csv, freeze.json | June tuning and pre-evaluation prediction checksums |
| ranking.csv, contrasts.csv, crawl.csv, curves.csv | Full graph, paired effects, individual runs and averages |
| mechanism.csv, neighborhood_cost.csv, traversal.csv | Decomposition, additional data and crawl resources |
| evaluation.json, verification.json, scores/ | Label audits, reference checks and per-source score arrays |
| cases.csv | Selected candidate rows for the two July examples. Empty July counts mean unpublished pairs. Empty closed ranks mean ineligible targets. |
| pair_components.csv, pair_breakdown.csv | July source-level contributions and weighted changes by training pair status |
| contributions.csv, panel.csv | Exploratory history contributions and time-series sensitivity |

The archived NPZ arrays contain article IDs and scores. There are no individual reading sessions. Statistical results use full-precision source data before rounding. Empirical tables in the TeX chapters are typeset explicitly. The worked example uses generated LaTeX rows. When changing the underlying experiment, refresh the corresponding text and tables too.

## Recompute from the full project

The source ZIP reproduces the report and its statistical figures. To replay both studies, use the project code and the processed v1.0.0 replay bundle. The raw XML is needed for graph extraction and the optional topic-marker analysis. See Appendix A and docs/VIWIKI_FULL_PROTOCOL.md in the project. The local benchmark output paths are deliberately kept separate from this report.

The optional extraction below runs only from the full project root, using the benchmark environment and frozen predictions. It checks the prediction digest and recreates tables/pair_components.csv from July relevance and ranks. Then rerun diagnostics.py in the report directory.

    PYTHONPATH=src .venv/bin/python reports/final_report_original_template/pair_audit.py

The source archive contains the resulting components, so this extraction is optional when rebuilding the document.

## Worked example in Chapters 4 and 5

The eight articles and future observations are synthetic. The source archive includes tables/example.tex, which supplies the adjacency matrix, PageRank trace, scores, rank map, crawl orders and retrieval measures. No study data are needed to compile these pages.

For a numerical check, run the following command from the **full project root** in the study environment with the checked Gensim build described in Appendix A.3.

    PYTHONPATH=src .venv/bin/python scripts/verify_method_example.py

The script reruns the project functions and compares the generated rows with the bundled file. It also solves the random-walk systems directly, checks the rooted HITS vector by singular value decomposition and enumerates the short cycles independently. Use the --write flag only when intentionally updating the example. If the graph changes, review the explanatory diagrams and calculations as well.

## Exploratory results in Sections 6.12–6.14

The course tables live in tables/course/. The ranking table includes separate embedding seeds and identical rankings from different scoring rules. The two figures course_effects.pdf and course_history.pdf use paired.csv and ranking.csv. The case identifiers and ranks are in cases.csv. Run the commands in Appendix A.3 from a separate copy of the full project to retrain. To replay fixed predictions, see reports/viwiki-2026/course-v2/README.md in the project.

## Follow-up analysis

Sections 3.4.1, 3.5.1, 6.8, 6.15 and Appendix A.4 describe exploratory work after the five monthly outcomes were known. The tables in tables/followup/ are separate from the frozen v1 and course evidence. Running diagnostics.py in the extracted ZIP checks the 6,000 run rows against their means, the overlap with the original budget curves, the July crossing rule, the June grid, the seed-level cosine estimates, the topic partitions and coverage bounds. It needs no network.

To regenerate those tables, work from a fresh copy of the project, using the environment and [v1 data bundle](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/v1.0.0/vi-full-v1-replay.tar.gz) described in docs/REPRODUCE_V1.md. Keep the course source and reports/viwiki-2026/course-v2/orders.npz from the study branch. Run these commands from the project root with the environment active. The embedding check requires the checked Gensim build and launches three independent single-worker jobs at once.

    export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
    python scripts/verify_release.py --data
    python scripts/review_budgets.py
    python scripts/review_rankings.py
    python scripts/review_embeddings.py

Three additional checks use data outside the replay archive. The first command needs the [May multistream XML](https://dumps.wikimedia.org/viwiki/20260501/) in data/raw/viwiki-benchmark-2026/ as listed in docs/evidence/acquisition-viwiki-2026.json. For the second, place [pagelinks](https://dumps.wikimedia.org/viwiki/20260501/viwiki-20260501-pagelinks.sql.gz) and [linktarget](https://dumps.wikimedia.org/viwiki/20260501/viwiki-20260501-linktarget.sql.gz) in .cache/revision/ using the original filenames. The script checks the dump SHA-1 digests and parses the compressed rows without a database import. The last command loads ten cached revision pages or requests their HTML from Vietnamese Wikipedia. A later rendering may differ. Compare response digests before interpreting differences.

    python scripts/review_vietnamese.py
    python scripts/review_edges.py
    python scripts/review_edges.py --html

| Files in tables/followup/ | Content |
|---|---|
| clickstream.json | Nine exact release URLs and compressed file sizes and SHA-256 values from the acquisition manifest |
| budget_runs.csv, budget_means.csv | Individual seed outcomes and means for five methods over 24 budgets and five months. Direct selection has no restart field value. |
| june.csv, rankings.csv, random_comparison.csv | Development grid, monthly score comparisons and paired July intervals. The analytic random expectation has no sampled ranking for recall. |
| embeddings.csv, embedding_runs.csv | Scores by seed and ensemble, walk digests and replay discrepancies. Only two-epoch cosine rankings have a frozen reference. |
| spelling.csv, topics.csv | Unresolved training mass by endpoint and the first matching template family in each source |
| sql_links.csv, sql_ceiling.csv, revisions.csv | Missing mapped pairs, expanded Count scores and oracle bounds, revision-specific anchor checks |

## Union and source holdout

From the full project, use the same environment, v1 replay inputs and the two checked May SQL dumps described above. The first command verifies the stored study plan, source code and predictions. Scoring the sealed November rankings needs the replay bundle and the project copy of reports/viwiki-2026/course-v2/holdout/. Rebuilding predictions and traversals also needs the union graph. Run the commands in this order.

    export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
    python scripts/review_lock.py verify
    python scripts/review_inference.py november
    python scripts/review_union.py
    python scripts/review_lock.py replay
    python scripts/review_lock.py original
    python scripts/review_inference.py original
    python scripts/review_traffic.py

The graph builder writes an ignored cache in .cache/review2/. The replay compares every newly generated ranking against the sealed arrays. The original mode creates a separate cache of the original panel. The inference code resamples sources within strata before applying the label filter. All intervals produced by these scripts are pointwise. The traffic check reruns all ten starts at 100,000 visits in July. It uses the original catalog and compares the full static traversal prefix against the v1 replay archive.

| Files in tables/followup/ | Content |
|---|---|
| paired_extra.csv | Original panel, five months. An empty ref denotes a score. Other rows report rule minus ref. |
| traffic_july.csv, main_page.csv | Static, union and Main Page checks for the traffic crawler, plus two popularity scores |
| holdout_seal.json, composition_november.csv | Archived copies of the plan, prediction digest and residual stratum totals |
| heldout_november.csv | Separate source draw, seven rankings, paired intervals and win and loss counts |

The code names body_hash and body_mix indicate static links first within count ties. The mark is extraction provenance, not a verified reader-visible location. The original and new source draws share the evaluation calendar. Commit 7acfae9 preserves the local prediction lock. The report ZIP includes summary tables. The project repository carries the larger prediction archive.

December has no reported score. When the official file is available, the following optional command uses the fixed rankings and the May title index. It prints the input digest and writes separate December files under reports/viwiki-2026/course-v2/.

    python scripts/review_inference.py december --file data/raw/viwiki-benchmark-2026/clickstream-viwiki-2026-12.tsv.gz

To rebuild the blank HUST SoICT starter from the current style and logo, run the following from the full project. The resulting ZIP has generic author and project fields, sample chapters and a Vietnamese README.

    python scripts/export_report_template.py
