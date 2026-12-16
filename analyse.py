"""Greedy modularity clustering with an integer priority queue. No graph library."""

import csv, hashlib, heapq, io, json, math, urllib.request, zipfile
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
SHA = "548eacff61bff564ab5007831fa4a7a30e1a3956075ffd24e43310ed33555842"
URL = "https://snap.stanford.edu/data/lastfm_asia.zip"


def load():
    p = ROOT / "data/raw/lastfm_asia_edges.csv"
    if not p.exists():
        with urllib.request.urlopen(URL, timeout=120) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        data = archive.read(
            next(k for k in archive.namelist() if k.endswith("/lastfm_asia_edges.csv"))
        )
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("Unknown edge list")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    assert hashlib.sha256(p.read_bytes()).hexdigest() == SHA
    with p.open() as f:
        return [(int(r["node_1"]), int(r["node_2"])) for r in csv.DictReader(f)]


def cluster(edges):
    m = len(edges)
    degree = Counter(i for edge in edges for i in edge)
    adj = {i: Counter() for i in degree}
    members = {i: [i] for i in degree}
    heap = []

    # Gain in modularity multiplied by 2m². Ignore non-neighbours, whose gain cannot be positive.
    def gain(a, b):
        return 2 * m * adj[a][b] - degree[a] * degree[b]

    def offer(i, j):
        a, b = sorted((i, j))
        heapq.heappush(heap, (-gain(a, b), a, b))

    for i, j in edges:
        adj[i][j] += 1
        adj[j][i] += 1
        offer(i, j)
    q = -sum(v * v for v in degree.values()) / (4 * m * m)
    trace = [[len(adj), round(q, 6)]]
    while heap:
        neg, a, b = heapq.heappop(heap)
        # A previous merge may have changed a candidate's weight.
        if a not in adj or b not in adj or -neg != gain(a, b):
            continue
        if neg >= 0:
            break
        q -= neg / (2 * m * m)
        degree[a] += degree[b]
        members[a].extend(members.pop(b))
        del adj[a][b]
        for c, v in adj.pop(b).items():
            if c == a:
                continue
            del adj[c][b]
            adj[c][a] += v
            adj[a][c] += v
        for c in adj[a]:
            offer(a, c)
        if len(adj) % 100 == 0:
            trace.append([len(adj), round(q, 6)])
    trace.append([len(adj), round(q, 6)])
    return sorted(members.values(), key=lambda x: (-len(x), min(x))), trace


def analyse(edges):
    parts, trace = cluster(edges)
    group = {u: i for i, part in enumerate(parts) for u in part}
    inside = Counter()
    cross = Counter()
    degree = Counter()
    for u, v in edges:
        a, b = sorted((group[u], group[v]))
        degree.update([u, v])
        if a == b:
            inside[a] += 1
        else:
            cross[a, b] += 1
    groups = []
    for i, part in enumerate(parts):
        external = sum(v for k, v in cross.items() if i in k)
        groups.append(dict(size=len(part), inside=inside[i], outside=external))
    # For the figure only, show the most connected accounts in the largest groups.
    nodes = []
    for i, part in enumerate(parts[:8]):
        ranked = sorted(part, key=lambda u: (-degree[u], u))[:32]
        for rank, u in enumerate(ranked):
            radius = math.sqrt(rank / 32)
            angle = rank * 2.39996 + i
            nodes.append(
                [
                    u,
                    i,
                    degree[u],
                    round(radius * math.cos(angle), 4),
                    round(radius * math.sin(angle), 4),
                ]
            )
    visible = {r[0] for r in nodes}
    view = [(u, v) for u, v in edges if u in visible and v in visible]
    return group, dict(
        groups=groups,
        links=[[a, b, w] for (a, b), w in sorted(cross.items())],
        total=len(edges),
        n=len(group),
        within=sum(inside.values()),
        trace=trace,
        nodes=nodes,
        edges=view,
    )


def main():
    edges = load()
    assert len(set(tuple(sorted(e)) for e in edges)) == len(edges) == 27806
    assert all(a != b for a, b in edges)
    group, r = analyse(edges)
    OUT.mkdir(exist_ok=True)
    with (OUT / "membership.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["account", "community"])
        w.writerows((i, group[i] + 1) for i in sorted(group))
    (OUT / "report.json").write_text(json.dumps(r, separators=(",", ":")) + "\n")
    print(
        len(r["groups"]), r["within"], r["trace"][-1], r["groups"][:8], len(r["edges"])
    )
    print("Displayed bridges", sum(group[u] != group[v] for u, v in r["edges"]))


if __name__ == "__main__":
    main()
