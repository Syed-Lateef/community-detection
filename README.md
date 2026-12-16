# Can a social network reveal its own communities?

Two listeners may never list the same favourite artist yet still share dozens of friends. Can we find groups using only who follows whom?

## The data

I used the [LastFM Asia edge list from Stanford SNAP](https://snap.stanford.edu/data/feather-lastfm-social.html) by Rozemberczki and Sarkar. Its SHA-256 matches the copy in my IISc assignment. Each of the **27,806** rows connects two of **7,624** anonymous accounts that followed each other. A link counts once. The algorithm never sees locations, names or music preferences.

![Eight communities in the LastFM network](results/chart.png)

Each point is an account and each line is a recorded mutual follow. Colour marks the computed group. To keep the picture legible it shows the 32 highest-degree accounts in each of the eight largest groups and all 1,499 links between those 256 accounts. Bigger dots have more links in the full network. Positions are for display only.

## How I found the groups

1. Start with every account alone. If two groups have more links between them than expected given their number of connections, merging them may help.
2. Score every neighbouring pair. The increase in modularity is `links_between / m − degree_A × degree_B / (2m²)`, where m is the total number of links and each degree is the sum of member degrees.
3. Merge the best pair and recalculate its neighbouring scores. Stop once no single merge improves the score. The number of groups is an output.

[analyse.py](analyse.py) implements the graph, priority queue, score updates and stopping rule using Python’s standard library. The tests independently recompute modularity from the final membership. This is a greedy approximation. Earlier merges cannot be undone.

## Results

| Full network | Result |
|---|---:|
| Communities | 43 |
| Links within a group | 26,222 (94.30%) |
| Links across groups | 1,584 (5.70%) |
| Modularity | 0.795976 |

Putting everybody in one group would keep 100% of links inside but score zero on modularity. The measured partition scores well because its internal links also exceed the degree-based expectation. These groups describe a snapshot of the network. They do not establish why members follow each other.

[Account membership](results/membership.csv) · [Group sizes, between-group counts, score history and plotted links](results/report.json)

The CSV numbers groups from 1. JSON indices start at 0. The first run downloads the public ZIP and verifies the edge list. For an offline run, put `lastfm_asia_edges.csv` in `data/raw/`.

## Reproduce the analysis

From this repository with Python 3.11 or newer, use a fresh virtual environment.

```sh
python -m pip install -r requirements.txt
python analyse.py
python -m unittest -v
python plot.py
```

The analysis writes the numbers to `results/`. The plotting script reads those numbers and redraws the figure.
