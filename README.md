# Wikipedia Navigation Mining

**How much of Vietnamese Wikipedia must we crawl to predict which link a reader follows next?**

[Report · 25 pages](reports/submission/Group01_Finalreport.pdf) · [Slides · 15 pages](reports/submission/Group01_Slide.pdf) · [Results](reports/README.md) · [Reproduce the study](docs/REPRODUCE_V1.md) · [Source guide](src/wikinav/README.md)

A breadth-first crawl reached 30 of the 32 articles linked from *Cá thái dương* (ocean sunfish). All 41 published July transitions went to one of the two pages it missed. The crawler already knew the title. Could it recommend that link without downloading the destination?

![Closed lists retain 90% of the reference score at 75,000 visits with prior traffic and 175,000 with observed inlinks. Both need 250,000 visits at 95%.](docs/figures/budget.png)

We replayed four crawl orders on **1,300,130 articles and 9,632,559 directed links**. Each visit reveals one article's outgoing links. The reference ranker, Count, sorts those links by published transitions from that article in March–May. We measure how much of its full-graph July NDCG@10 survives a page budget.

## Does the destination need a local copy?

| Service | How it finds pages | Visits | Score retained | Eligible sources reached |
|---|---|---:|---:|---:|
| Local copies of both pages | Follow links, prioritizing past incoming traffic | 75,000 | 90.15% | 17.30% |
| Same service, all ten runs above 90% | Same crawl order | 100,000 | 91.29% | 21.95% |
| A resolved title is enough | Fetch all sources with past outgoing traffic directly | 42,238 | 96.68% | 9.75% |

The last row changes both access to the catalog and which destinations qualify. Holding the 42,238 sources fixed, requiring local copies drops retention to **81.14%**. [Compare the two rules at equal budgets.](reports/final_report_original_template/tables/followup/budget_means.csv)

![Direct selection trails the traffic frontier with closed lists but leads with open lists at 100,000 visits.](docs/figures/catalog.png)

**Why can a crawler reach so few articles and still score well?** Only 3,904 of 21,000 sampled sources had a published July transition. The traffic crawler reached 89.88% of that weighted group at 100,000 visits. The ranking average gives a missed labeled source zero and excludes sources without labels. Coverage counts both groups.

## Where does the remaining loss come from?

We held the ranker fixed and changed the link inventory. Combining wikitext links with the May database tables raised the best achievable July score from 0.8466 to 0.9796. With the broader graph, ordering accounts for 71% of the traffic crawler's remaining gap. Only the last row below uses the broader graph.

![July shortfall split into excluded destinations, missed sources, ordering and missing links. The ordering loss is 0.1929 out of 0.2723 on the combined graph.](docs/figures/gaps.png)

More links made ranking harder for articles without past clicks. When counts tie, we put links extracted from article text first, then use short return paths and position. On **3,604 different sources** with November labels, the rule improved NDCG@10 from **0.7827 to 0.8147**. The paired 95% interval for the gain was [0.0234, 0.0406]. The sources were new to the evaluation. The month had already been studied.

[Prediction lock](reports/viwiki-2026/course-v2/holdout/seal.json) · [Paired results](reports/final_report_original_template/tables/followup/heldout_november.csv) · [Why PageRank and cycles behave differently](reports/README.md#ranking-the-same-links)

## Check the numbers

From the repository root, Python 3.11 or newer can read all 6,000 stored runs using only the standard library.

~~~sh
PYTHONPATH=src python3 -m wikinav
PYTHONPATH=src python3 -m wikinav --target 95
PYTHONPATH=src python3 -m wikinav --mode open --month 2026-11
~~~

The first two columns give the earliest measured budget that meets the target at every larger checkpoint, averaged across starts and then required of every start. Run **make check** to verify the archived inputs and regression tests. The [replay guide](docs/REPRODUCE_V1.md) covers the 316 MiB data download and independent scoring.

| Study stage | Implementation | Evidence |
|---|---|---|
| Build the graph | [Wikitext parser](src/wikinav/wikitext.py) · [Snapshot builder](scripts/build_vi_full.py) | [Graph statistics](reports/viwiki-2026/research/summary.json) |
| Sample and crawl | [Source sampling](scripts/freeze_vi_full.py) · [Frontier policies](src/wikinav/full_crawl.py) | [Start sets](reports/viwiki-2026/research/frozen-v1/starts.csv) · [Individual runs](reports/final_report_original_template/tables/followup/budget_runs.csv) |
| Score links | [Count and PPR](src/wikinav/full_predict.py) · [HITS and cycles](src/wikinav/course_graph.py) · [Node2Vec](src/wikinav/course_walks.py) | [Ranking results](reports/viwiki-2026/course-v2/ranking.csv) |
| Evaluate | [Paired estimates](src/wikinav/full_evaluate.py) · [Independent checks](scripts/verify_vi_full_results.py) | [Primary contrasts](reports/viwiki-2026/full-v1/contrasts.csv) · [November test](scripts/review_inference.py) |

## Study and credits

Group 01, Web Mining IT4868E, Hanoi University of Science and Technology. Pham Cong Hoang (lead), Nguyen Hoang Quan, Doan Hai Dang and Nguyen Ba Dat.

[Data and credits](data/README.md) · [Study design](docs/PROTOCOL.md) · [Detailed methods and references](reports/final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Original release](https://github.com/kongwoang/wikipedia-navigation-mining/tree/release)
