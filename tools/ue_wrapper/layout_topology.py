"""Reusable mesh connectivity and physical scale."""
from collections import defaultdict
import numpy as np
from damage_projection import METRES_PER_UNIT


def edges(faces):
    owners = defaultdict(list)
    for i, (a, b, c) in enumerate(faces):
        for x, y in ((a, b), (b, c), (c, a)):
            owners[min(x, y), max(x, y)].append((i, x < y))
    return owners


def components(count, links):
    neighbors = [[] for _ in range(count)]
    for i, j in links:
        neighbors[i].append(j)
        neighbors[j].append(i)
    labels = [-1] * count
    index = 0
    for root in range(count):
        if labels[root] >= 0:
            continue
        labels[root] = index
        todo = [root]
        while todo:
            for j in neighbors[todo.pop()]:
                if labels[j] < 0:
                    labels[j] = index
                    todo.append(j)
        index += 1
    return labels


def topology(positions, triangles):
    owners = edges(triangles)
    links = [(uses[0][0], j) for uses in owners.values() for j, _ in uses[1:]]
    labels = components(len(triangles), links)
    points = np.array(positions, dtype=float)[triangles]
    a, b, c = points.transpose(1, 0, 2)
    volume = np.sum(a * np.cross(b, c), axis=1) / 6
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    summaries = []
    for label in range(max(labels) + 1):
        which = np.flatnonzero(np.asarray(labels) == label)
        summaries.append(dict(triangles=len(which), signed_volume=float(volume[which].sum()),
                              area=float(areas[which].sum()), minimum=points[which].min((0, 1)).tolist(),
                              maximum=points[which].max((0, 1)).tolist()))
    return dict(component_ids=labels, components=summaries,
                boundary_edges=sum(len(v) == 1 for v in owners.values()),
                nonmanifold_edges=[list(k) for k, v in owners.items() if len(v) > 2],
                winding_conflicts=sum(len(v) == 2 and v[0][1] == v[1][1] for v in owners.values()),
                degenerate_faces=int((areas == 0).sum()), unique_positions=len(set(map(tuple, positions))))


def split_fans(positions, triangles):
    """Keep connected corner fans over ordinary edges. Never link across a three-face edge."""
    links = []
    for edge, uses in edges(triangles).items():
        if len(uses) == 2:
            for v in edge:
                links.append(tuple(3*i + triangles[i].index(v) for i, _ in uses))
    labels = components(len(triangles)*3, links)
    source = [-1] * (max(labels) + 1)
    for i, label in enumerate(labels):
        source[label] = triangles[i//3][i%3]
    faces = [labels[i:i+3] for i in range(0, len(labels), 3)]
    return [positions[v] for v in source], faces, source
