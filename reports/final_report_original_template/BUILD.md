# Wikipedia Navigation Mining · IT4868E

The report combines vi-full-v1 and the exploratory IT4868E comparison. It uses the team's original template in main.tex. The report and supplied figures are in English. Extract the archive into an empty directory. Keep the TeX files together and preserve the report_assets and tables directories.

## Compile the report

Use pdfLaTeX with a full TeX Live installation, including the T5 Vietnamese fonts, newpx, extreport, TikZ, algorithm, algpseudocode and xurl. The tested distribution was TeX Live 2026. In Overleaf select main.tex and pdfLaTeX. Locally run the following command three times, allowing the cross-references and lists to settle.

    pdflatex -interaction=nonstopmode -halt-on-error -jobname=Wikipedia_Navigation_Original_Template main.tex

The bibliography is embedded in references.tex. The charts are bundled as vector PDFs. Compiling the document requires neither Python nor internet access.

## Rebuild the statistical figures and inspect the evidence

Use Python 3.11 or newer with NumPy and Matplotlib. The tested versions were NumPy 2.3.5 and Matplotlib 3.11.2. Run from the extracted directory with normal Python assertions enabled.

    python diagnostics.py
    python figures.py

The first command checks the SHA-256 digests for the two sample lists, six evaluation tables and five monthly score files. It also checks the monthly estimates, group contributions and the per-source decomposition for July. It writes panel.csv, contributions.csv and pair_breakdown.csv in tables. The second command regenerates twelve vector charts. The other nineteen figures are typeset in the chapter files with TikZ and LaTeX. Recompile after changing the figures.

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

The source ZIP reproduces the report and its statistical figures. To replay both studies, use the project code and the processed v1.0.0 replay bundle. The raw XML is needed only to extract the graph again. See Appendix A and docs/VIWIKI_FULL_PROTOCOL.md in the project. The local benchmark output paths are deliberately kept separate from this report.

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
