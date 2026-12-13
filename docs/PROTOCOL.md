# Study design

The primary analysis asks whether a graph prior orders tied links better, whether that effect varies with source history, and how much score is recovered by allowing unfetched targets. [Primary configuration](../configs/vi-full-v1.toml) · [Additional algorithms](../configs/vi-course-v2.toml)

## What the crawler sees

Each article ID is a vertex. Outgoing links come from the first occurrence of each resolved article in the 1 May 2026 wikitext. Remove self-links, references, template contents and non-article destinations. Preserve first position before any eligibility filter. Keep a separate table of mapped monthly transitions, including those absent from the static links.

Each of ten starts uses 20 articles drawn by hashing the catalog with seeds 2601–2610. The frontier holds discovered pages waiting for a visit. Breadth-first search visits the oldest entry. The other policies select a random entry, the page with the most observed incoming links, or the one with the most past incoming transitions. Each restart from the catalog costs one visit. On the refined grid, all four 90% thresholds precede the first restart.

| Decision | Evidence available | Score consequence |
|---|---|---|
| Fetch | Catalog, visited rows and policy-specific history | A missed source with labels gets zero |
| Admit | Direct links resolved through the same title index | A closed list also requires a fetched destination |
| Rank | Past counts, structural features or both | Filter the complete order before taking the first ten |

Direct selection bypasses the frontier and ranks catalog articles by past **outgoing** volume. It changes two factors relative to the traffic frontier. The clearest admission test compares open and closed lists on the same crawl prefix.

## Who contributes to a score?

The 360,335 eligible articles have 5–500 direct links and exclude 9,947 previously inspected articles. March–May outgoing volume sets the strata. June supplies 977 labeled sources among 5,250 development articles. A separate sample of 21,000 supplies the evaluation sources. Predictions are frozen before scoring July and reused through November.

| Training volume | Population | Evaluation draw | Labeled in July |
|---|---:|---:|---:|
| 0 | 325,206 | 16,000 | 139 |
| 1–99 | 20,860 | 2,000 | 940 |
| 100–999 | 12,004 | 2,000 | 1,836 |
| 1,000 or more | 2,265 | 1,000 | 989 |

Weight each source by its population divided by its draw size. For instance, each sampled zero-history source represents 20.33 articles. Only labeled sources enter the mean NDCG. Missing labels cannot be imputed from a low count.

![The change from adding PPR or first-link position varies by source history.](figures/history.png)

## Scores and uncertainty

Use gain log₂(1 + published transitions) and divide the gain at rank *i* by log₂(1 + *i*). Normalize by the best ordering of **all published targets**, even those the crawler cannot return. This keeps the denominator constant when the list changes. Retention divides a crawl's weighted score by the full static Count score in the same month.

The three July contrasts use 5,000 paired bootstrap draws within strata, including unlabeled sources before filtering. The crawl comparison also resamples the ten starts. Bonferroni-adjusted percentile intervals give 95% family coverage for the three planned comparisons. Later intervals are unadjusted.

## Evidence collected after the primary study

The original grid had seven checkpoints. We later added 17, a direct catalog policy, graph and embedding comparisons, and the union of static and database links. The July results informed those choices. The best June mixture uses 75% normalized short-cycle credit and 25% reciprocal position. It breaks ties among static links. Database-only links follow static links at the same count and use cycles on the union.

For the separate November test we excluded both original panels and drew 21,000 articles from the remaining 334,085. We [locked seven rankings and the planned contrasts](../reports/viwiki-2026/course-v2/holdout/seal.json) before scoring this sample. The month and many possible destinations were already familiar. The local lock records the evaluation sequence and provides no external preregistration.

The two original protocol files are archived byte-for-byte as [research inputs](../data/versions/protocols.zip). Changing their language would invalidate the recorded SHA-256 digests. The verification command restores and checks those bytes locally. This page describes the study in English.
