# Can friendships reveal communities?

If all you had was a list of people who follow each other, could you find their social circles? I tested that question on 7,624 anonymous LastFM accounts. The algorithm found **43 communities**. Of the 27,806 mutual follows, **26,222 (94.30%)** connect accounts in the same community.

![All 7,624 listeners in the 43 communities found by the algorithm](results/chart.png)

Each dot represents one account. Larger dots have more neighbours. The numbered clusters run from largest to smallest. Colours repeat. Each faint line inside a cluster is a mutual follow. Lines between clusters combine all links for that pair of groups, with thicker lines for more links. The layout packs circles together for readability, so distances have no social meaning.

## What the raw data looks like

The [LastFM Asia dataset from Stanford SNAP](https://snap.stanford.edu/data/feather-lastfm-social.html) by Rozemberczki and Sarkar records mutual follows in March 2020. These are the first three rows of the edge list.

| Account A | Account B | What we learn |
|---:|---:|---|
| 0 | 747 | Accounts 0 and 747 follow each other. |
| 1 | 4257 | Account 1 has a connection to 4257. |
| 1 | 2194 | Account 1 has another connection to 2194. |

A row counts once even though the connection works both ways. I checked the file against a known SHA-256 digest and checked for duplicates, reversed pairs and links back to the same account. All 27,806 rows passed. I then built a list of neighbours for each account. Country and listening preferences never enter the calculation.

The length of that list is an account’s **degree**. Here 1,754 accounts have just one neighbour, while account 7237 has 216. A popular account might have many ties to a group just because it has many ties overall. The analysis needs to account for that.

## How I found the groups

Imagine disconnecting every friendship and reconnecting the loose ends at random. Each account keeps its number of link ends. This gives a baseline for how many links we would expect between two groups based on popularity alone.

1. Start with 7,624 groups of one account each.
2. For every pair of connected groups, compare the real link count with the baseline. A larger surplus makes a better merge.
3. Join the best pair. Every link between them is now internal. Update the neighbouring groups’ scores.
4. Stop when no merge can improve the score. Each accepted merge removes one group, so **7,624 − 7,581 = 43**.

### Look inside merge 4,000

A group of 478 accounts joined a single account. The group had 8,188 link ends. The new account had three, and **all three** led into that group. The baseline predicts only 8,188 × 3 ÷ 55,612 ≈ 0.44 links. There are 55,612 ends because each of 27,806 links has two ends.

The merge added three internal links, taking the network total to 17,327. At that point there were 3,624 groups, the largest contained 1,083 accounts and the score was 0.5111.

![Progress of modularity, internal links and largest group over all 7,581 merges](results/progress.png)

The dotted line marks merge 4,000. Notice how the largest group can stay the same size while internal links keep increasing. During those stretches the algorithm is joining smaller groups elsewhere.

### How the score works

**Modularity** measures how much more often links stay inside groups than the baseline predicts. For each group, divide its internal links by all links. Subtract the square of its share of the network’s link ends. Add those differences across all groups.

With `m` total links, joining A and B changes modularity by

```text
expected links = degree_A × degree_B / (2 × m)
gain = (actual links between A and B − expected links) / m
```

[analyse.py](analyse.py) implements greedy modularity clustering with Python’s standard library. It ranks candidates by the integer `2 × m × actual − degree_A × degree_B` to avoid floating-point tie errors. Equal scores use the smaller pair of root IDs. A priority queue stores candidates and skips outdated scores. The smaller root ID survives a merge. These temporary IDs differ from the final community numbers.

## What the results mean

| Measurement | Result |
|---|---:|
| Links within groups | 26,222 (94.30%) |
| Links between groups | 1,584 (5.70%) |
| Group pairs with at least one cross-group link | 127 |
| Expected share within groups under the baseline | 14.71% |
| Modularity, calculated before rounding | 0.795976 |

Putting everyone into one group would give 100% internal links. The baseline would also predict 100%, so the score would be zero. Here the difference is about **79.60 percentage points**. This is a measure of network structure, not classification accuracy.

- The five largest groups contain 5,680 accounts. Six groups have just three accounts each.
- Groups 1 and 5 share 159 links, the most of any pair. Distinct circles can still be connected.
- This is one possible grouping. Greedy merges cannot be undone, and modularity can favour combining small groups. The links alone cannot explain why people follow each other.

## Inspect the evidence

- [Account membership](results/membership.csv) lists all 7,624 IDs and their final groups, numbered from 1.
- [Merge history](results/merges.csv) records all 7,581 decisions, including both group sizes, degree totals, links joined and running score.
- [Full network](results/report.json) supplies the interactive portfolio. Each node is `[account, group_index, degree, x, y]`. Group indices start at 0. The `edges` array contains every original pair. The `links` array contains group pairs and their counts. Each `history` row follows the merge CSV column order without the step number.

## Reproduce the results

Use Python 3.11 or newer in a fresh virtual environment. The first run fetches the public archive. For offline use, put `lastfm_asia_edges.csv` in `data/raw/`.

```sh
python -m pip install -r requirements.txt
python analyse.py
python -m unittest -v
python plot.py
```

[Tests](test_analysis.py) check a small graph of two triangles, verify the full network and layout, replay every merge and independently calculate the final score. [plot.py](plot.py) uses Matplotlib to render both figures from the exported report.
