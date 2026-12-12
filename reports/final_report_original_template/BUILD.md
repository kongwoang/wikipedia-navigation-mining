# Wikipedia Navigation Mining · IT4868E

The vi-full-v1 report uses the team's original template in main.tex. The report and supplied figures are in English. Extract the archive into an empty directory. Keep the TeX files together and preserve the report_assets and tables directories.

## Compile the report

Use pdfLaTeX with a full TeX Live installation, including the T5 Vietnamese fonts, newpx, extreport, TikZ and xurl. The tested distribution was TeX Live 2026. In Overleaf select main.tex and pdfLaTeX. Locally run the following command three times, allowing the cross-references and lists to settle.

    pdflatex -interaction=nonstopmode -halt-on-error -jobname=Wikipedia_Navigation_Original_Template main.tex

The bibliography is embedded in references.tex. The charts are bundled as vector PDFs. Compiling the document requires neither Python nor internet access.

## Rebuild the statistical figures and inspect the evidence

Use Python 3.11 or newer with NumPy and Matplotlib. The tested versions were NumPy 2.3.5 and Matplotlib 3.11.2. Run from the extracted directory with normal Python assertions enabled.

    python diagnostics.py
    python figures.py

The first command checks the SHA-256 digests for the two sample lists, six evaluation tables and five monthly score files. It also checks the monthly estimates, group contributions and the per-source decomposition for July. It writes panel.csv, contributions.csv and pair_breakdown.csv in tables. The second command regenerates ten vector charts. The other six diagrams are native TikZ in the chapter files. Recompile after changing the figures.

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

The archived NPZ arrays contain article IDs and scores. There are no individual reading sessions. Statistical results use full-precision source data before rounding. Text tables in the TeX chapters are typeset explicitly. When changing the underlying experiment, refresh the corresponding text and tables too.

## Recompute from the full project

The source ZIP reproduces the report and its statistical figures. Reconstructing the original experiment also requires the project code, raw dumps, monthly Clickstream files, mapping database, and local frozen artifacts. See Appendix A and docs/VIWIKI_FULL_PROTOCOL.md in the project. The local benchmark output paths are deliberately kept separate from this report.

The optional extraction below runs only from the full project root, using the benchmark environment and frozen predictions. It checks the prediction digest and recreates tables/pair_components.csv from July relevance and ranks. Then rerun diagnostics.py in the report directory.

    PYTHONPATH=src .venv/bin/python reports/final_report_original_template/pair_audit.py

The source archive contains the resulting components, so this extraction is optional when rebuilding the document.
