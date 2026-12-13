# Evaluation results

[Report](submission/Group01_Finalreport.pdf) · [Slides](submission/Group01_Slide.pdf) · [Extended report](final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Study design](../docs/PROTOCOL.md)

## How the sample changes the graph

The median article has two outgoing links. The initial 9,947-article sample had a median of 30. The 100,000-article collection deliberately included both endpoints of training pairs. A crawler spending 100,000 visits has no such guarantee.

![Out-degree distributions of the core, enriched sample and complete graph. Only 28.45% of all articles have five or more destinations.](../docs/figures/degree.png)

[Degree distributions](viwiki-2026/research/ccdf.csv) · [Cohorts](viwiki-2026/research/cohorts.csv) · [Sampling weights](viwiki-2026/research/frozen-v1/manifest.json)

## Three planned comparisons

In July the local Personalized PageRank prior could only break ties in historical counts. We also tested whether its effect differed below 100 training transitions. Both intervals include zero. At 100,000 breadth-first visits, allowing known but unfetched targets increased NDCG@10 from 0.3343 to 0.4079.

![July estimates and Bonferroni-adjusted 98.33% intervals. The open-list gain is 0.0736 with bounds 0.0665 and 0.0810.](../docs/figures/primary.png)

[Contrasts and interval bounds](viwiki-2026/full-v1/contrasts.csv) · [Scores by model and stratum](viwiki-2026/full-v1/ranking.csv) · [Source and target losses](viwiki-2026/full-v1/mechanism.csv)

## Ranking the same links

Popularity across Wikipedia and relevance to one article can disagree. *Thực vật có hoa* had 265,430 incoming links but only 164 published incoming transitions in training. Global PageRank scored 0.0889 in July, below the exact random-order expectation of 0.2027. Among destinations without a published training transition from the current article, short cycles recovered 44.52% at ten.

![Paired comparisons of graph scope, traffic-weighted walks and fusion rules on identical candidates.](../docs/figures/course_effects.png)

[Random-order baseline](final_report_original_template/tables/followup/random_comparison.csv) · [Algorithm comparison](viwiki-2026/course-v2/ranking.csv) · [Training sensitivity](final_report_original_template/tables/followup/embeddings.csv)

## What changed after July?

Opening the candidate list helped in all five months. In August local PPR reduced NDCG by 0.0097. Monthly intervals are pointwise 95% intervals. They have no correction for repeated comparisons.

![Changes with frozen rankings from July through November. The gain from accepting unfetched targets stays above 0.07.](../docs/figures/months.png)

The set of sources with published labels also changed. The 2,916 sources observed in all five months scored progressively lower, even as their share of the labeled population rose.

![Full Count on recurring and intermittent sources, with the changing population average between them.](../docs/figures/panel.png)

[Common-source panel](final_report_original_template/tables/panel.csv) · [Per-run budget results](final_report_original_template/tables/followup/budget_runs.csv)

## When more links hurt

On the 139 July sources without published training history every count tied. Adding database links without changing the tie rule pushed relevant targets down the list. Their average fell from 0.2135 to 0.1207.

![Combining link inventories helped across the sample and reduced scores on sources without history.](../docs/figures/sql_comparison.png)

We fixed a rule that preserves text links first within count ties, then tested it on previously unsampled sources. Of 3,604 November sources, 373 gained, 169 lost and 3,062 tied. The separate comparison of cycles plus position against cycles alone on static links had an interval spanning zero.

[Graph coverage](final_report_original_template/tables/followup/sql_ceiling.csv) · [Frozen November predictions](viwiki-2026/course-v2/holdout/) · [Paired results](final_report_original_template/tables/followup/heldout_november.csv)
