# Data and credits

The graph comes from the [Vietnamese Wikipedia dump of 1 May 2026](https://dumps.wikimedia.org/viwiki/20260501/). Vietnamese Wikipedia contributors wrote the articles. Tracked titles and revision IDs preserve their original spelling so each record can be traced to its [article history](https://vi.wikipedia.org/). Consult the [Wikimedia reuse guidance](https://www.mediawiki.org/wiki/Wikimedia_APIs/Content_reuse) for text and media attribution.

The Wikimedia Foundation's [Wikipedia Clickstream](https://meta.wikimedia.org/wiki/Research:Wikipedia_clickstream) provides monthly transitions from March to November 2026. The project uses aggregate counts, with no individual reading histories. See the [Clickstream documentation](https://dumps.wikimedia.org/other/clickstream/readme.html) and [file URLs and digests](../reports/final_report_original_template/tables/followup/clickstream.json).

| Input | Location |
|---|---|
| Primary replay | [Bundle checksums](versions/vi-full-v1/SHA256SUMS) · [Restore and verify](../docs/REPRODUCE_V1.md) |
| Raw XML, earlier article collections and revision archives | [Data release](https://github.com/kongwoang/wikipedia-navigation-mining/releases/tag/data-viwiki-v1.0.0) · [Checksums](versions/viwiki-v1.0.0/SHA256SUMS) |
| API sample of 10,000 articles | [Revision index](corpora/viwiki-10000/pages.csv) · [Manifest](corpora/viwiki-10000/manifest.json) |
| Historical inputs | [Acquisition log](../docs/evidence/acquisition-viwiki-2026.json) · [Pre-evaluation protocol originals](versions/protocols.zip) |
| Additional links | The May pagelinks and linktarget tables, joined by ID. [Method and file requirements](../reports/final_report_original_template/BUILD.md#follow-up-analysis) |

The study uses Python, DuckDB, NumPy, SciPy, mwparserfromhell, Matplotlib and Gensim. Their upstream licenses apply. The [local Gensim build](../scripts/install_gensim_fix.py) verifies upstream source hashes, adjusts BLAS wrappers and checks the compiled extension. It is a project-specific build. Algorithm papers and data references appear in the [bibliography](../reports/submission/tex/references.tex).
