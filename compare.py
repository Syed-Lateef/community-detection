"""Independent community comparison. Only standard Python and an optional native kernel."""

import csv, ctypes, gzip, hashlib, json, os, random, time, urllib.request
from collections import Counter
from analyse import load, ROOT, OUT


def networks():
    yield "LastFM", load()
    path = ROOT / "data/raw/Wiki-Vote.txt"
    if not path.exists():
        with urllib.request.urlopen(
            "https://snap.stanford.edu/data/wiki-Vote.txt.gz", timeout=60
        ) as response:
            path.write_bytes(gzip.decompress(response.read()))
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "d2afbedf262126f820c6b3dd9f39a6d68e6f5ea839c0508297032ca77578b28a"
    ):
        raise ValueError("Unknown Wiki-Vote edge list")
    rows = [
        tuple(map(int, line.split()))
        for line in path.read_text().splitlines()
        if not line.startswith("#") and line.strip()
    ]
    assert len(rows) == 103689 and len(set(rows)) == 103689
    yield "Wiki-Vote", rows


def project(rows):
    edges = sorted({tuple(sorted((a, b))) for a, b in rows if a != b})
    nodes = sorted({u for edge in edges for u in edge})
    lookup = {u: i for i, u in enumerate(nodes)}
    return nodes, [(lookup[a], lookup[b]) for a, b in edges]


def graph(n, edges):
    adj = [Counter() for _ in range(n)]
    for a, b in edges:
        adj[a][b] += 1
        adj[b][a] += 1
    return adj


def components(n, edges):
    adj = graph(n, edges)
    ids = [-1] * n
    for start in range(n):
        if ids[start] != -1:
            continue
        ids[start] = start
        todo = [start]
        for u in todo:
            for v in adj[u]:
                if ids[v] == -1:
                    ids[v] = start
                    todo.append(v)
    return ids


def modularity(edges, labels):
    # Always compare to original edges, including ones removed to split the graph.
    degree = Counter(labels[u] for pair in edges for u in pair)
    within = sum(labels[u] == labels[v] for u, v in edges)
    return within / len(edges) - sum(
        (k / (2 * len(edges))) ** 2 for k in degree.values()
    )


def betweenness(n, edges):
    if os.getenv("BRIDGES"):
        lib = ctypes.CDLL(os.environ["BRIDGES"])
        m = len(edges)
        ends = (ctypes.c_int * (2 * m))(*(i for pair in edges for i in pair))
        scores = (ctypes.c_double * m)()
        lib.scores.restype = None
        lib.scores(n, m, ends, scores, 12)
        return list(scores)
    adj = graph(n, edges)
    scores = Counter()
    for root in range(n):
        depth = {root: 0}
        queue = [root]
        paths = Counter({root: 1})
        for u in queue:
            for v in adj[u]:
                if v not in depth:
                    depth[v] = depth[u] + 1
                    queue.append(v)
                if depth[v] == depth[u] + 1:
                    paths[v] += paths[u]
        credit = Counter()
        for v in reversed(queue):
            for u in adj[v]:
                if depth[u] + 1 == depth[v]:
                    share = (1 + credit[v]) * paths[u] / paths[v]
                    credit[u] += share
                    scores[min(u, v), max(u, v)] += share / 2
    return [scores[e] for e in edges]


def divisive(n, edges, patience=5, budget=1500, split_limit=20):
    remaining = edges.copy()
    labels = components(n, edges)
    levels = [(0, labels, modularity(edges, labels))]
    best = 0
    cuts = []
    while remaining and len(cuts) < budget:
        scores = betweenness(n, remaining)
        # Only break numerical ties by edge ID. Recompute after every cut.
        idx = max(range(len(scores)), key=lambda i: round(scores[i], 7))
        cuts.append((*remaining.pop(idx), round(scores[idx], 6)))
        partition = components(n, remaining)
        if partition != labels:
            labels = partition
            q = modularity(edges, labels)
            levels.append((len(cuts), labels, q))
            print("split", len(cuts), len(set(labels)), q, flush=True)
            if q > levels[best][2] + 1e-12:
                best = len(levels) - 1
            if len(levels) - 1 >= split_limit:
                return levels, best, cuts, "split limit"
            if len(levels) - 1 - best >= patience:
                return levels, best, cuts, "plateau"
    return levels, best, cuts, "budget" if remaining else "complete"


def louvain(n, edges, seed=259):
    """Move nodes for positive modularity gain, then contract the communities."""
    rng = random.Random(seed)
    adj = graph(n, edges)
    owners = list(range(n))
    twice = 2 * len(edges)
    trace = []
    while True:
        ids = list(range(len(adj)))
        strength = [sum(row.values()) for row in adj]
        total = strength.copy()
        order = ids.copy()
        sweeps = 0

        def snapshot():
            raw = [ids[g] for g in owners]
            smallest = {}
            return [smallest.setdefault(g, i) for i, g in enumerate(raw)]

        while True:
            rng.shuffle(order)
            moved = 0
            for u in order:
                old = ids[u]
                k = strength[u]
                total[old] -= k
                # A self-loop moves with its node, so cancels in gain differences.
                links = Counter()
                for v, w in adj[u].items():
                    if u != v:
                        links[ids[v]] += w

                def gain(g):
                    return twice * links[g] - k * total[g]

                chosen = old
                for g in sorted(links):
                    if gain(g) > gain(chosen):
                        chosen = g
                if gain(chosen) < 0:
                    chosen = total.index(0)
                ids[u] = chosen
                total[chosen] += k
                moved += chosen != old
            sweeps += 1
            if not trace:
                labels = snapshot()
                trace.append(("First sweep", labels, modularity(edges, labels)))
            if not moved:
                break
        labels = snapshot()
        remap = {g: i for i, g in enumerate(sorted(set(ids)))}
        if len(remap) == len(adj):
            break
        trace.append(("Level " + str(len(trace)), labels, modularity(edges, labels)))
        owners = [remap[ids[g]] for g in owners]
        # Store both directions, including both contributions to an internal edge.
        merged = [Counter() for _ in remap]
        for u, row in enumerate(adj):
            for v, w in row.items():
                merged[remap[ids[u]]][remap[ids[v]]] += w
        adj = merged
    return trace


def summary(name, rows, gn):
    nodes, edges = project(rows)
    n = len(nodes)
    levels, best, cuts, stop, elapsed = gn
    start = time.perf_counter()
    trace = louvain(n, edges)
    runtime = time.perf_counter() - start

    def describe(record):
        label, ids, q = record
        counts = Counter(ids)
        return dict(
            label=label, groups=len(counts), q=round(q, 7), largest=max(counts.values())
        )

    with (OUT / (name + "-members.csv")).open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["node", *[f"cut_{x[0]}" for x in levels], *[x[0] for x in trace]])
        for i, node in enumerate(nodes):
            w.writerow([node, *[nodes[x[1][i]] for x in levels + trace]])
    with (OUT / (name + "-cuts.csv")).open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["from", "to", "betweenness"])
        w.writerows((nodes[a], nodes[b], s) for a, b, s in cuts)
    # Record only the two branches created at each split. IDs are original IDs.
    splits = []
    for (_, prev, _), (cut, ids, _) in zip(levels, levels[1:]):
        changed = next(i for i in range(n) if prev[i] != ids[i])
        a, b = prev[changed], ids[changed]
        splits.append([cut, nodes[a], nodes[b], ids.count(a), ids.count(b)])
    return dict(
        name=name,
        n=n,
        rows=len(rows),
        edges=len(edges),
        gn=list(map(describe, levels)),
        best=best,
        stop=stop,
        cuts=len(cuts),
        seconds=round(elapsed, 3),
        splits=splits,
        louvain=list(map(describe, trace)),
        louvainSeconds=round(runtime, 3),
    )


def main():
    OUT.mkdir(exist_ok=True)
    results = []
    for name, rows in networks():
        nodes, edges = project(rows)
        start = time.perf_counter()
        data = divisive(len(nodes), edges)
        results.append(summary(name, rows, (*data, time.perf_counter() - start)))
    publish(results)


def publish(results):
    (OUT / "comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    from tree import plot

    plot(results)


if __name__ == "__main__":
    main()
