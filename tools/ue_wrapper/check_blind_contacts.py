"""Post-run FCA comparison. No proof identifier enters the generator."""
import argparse
import json
from pathlib import Path

import numpy as np
import damage_identity as di
import damage_benchmark as b
import damage_exterior as exterior
import fca_contacts as historical


def indirect(rows,labels,pair):
    """Report candidate detours only within one mark and one artwork tier."""
    from collections import defaultdict,deque
    start,end = pair
    found = []
    for i,row in enumerate(rows):
        for tier,size in enumerate(row['levels']):
            if size<3:
                continue
            edges = defaultdict(set)
            for f,j,tiers in row['crossings']:
                if tier in tiers:
                    a,b = int(labels[f]),int(labels[j])
                    edges[a].add(b)
                    edges[b].add(a)
            paths = deque([[start]])
            seen = {start}
            while paths:
                path = paths.popleft()
                if path[-1]==end:
                    if 3<=len(path)<=size:
                        found.append((i,tier,path))
                    break
                for b in sorted(edges[path[-1]]-seen):
                    seen.add(b)
                    paths.append(path+[b])
    return found


def compare(source,receipt):
    raw = source.read_bytes()
    g = di.read(raw)[0]
    rc = b.rc
    b.check('fca',rc.w.digest(raw))
    if receipt['source']!=di.identity(g,rc.w.digest(raw),0,rc.w.METRES_PER_UNIT):
        raise ValueError('Mismatched blind receipt')
    mesh = rc.Mesh(list(g.points),np.array([v[0] for v in g.corners]).reshape(-1,3).tolist())
    skin = exterior.skin(mesh,96)
    def pair(a,b):
        return tuple(sorted((int(a),int(b))))
    labels = dict(zip(skin.parent,skin.labels))
    reachable = {pair(skin.labels[i],skin.labels[j]) for i,j in skin.joins}
    painted = {pair(labels[f],labels[j]) for m in receipt['marks'] for f,j,tiers in m['crossings']}
    previous = {pair(*p) for p in historical.JOINS}
    return dict(previous=len(previous),reachable=sorted(previous&reachable),
                no_direct_edge=sorted(previous-reachable),
                detours=[indirect(receipt["marks"],labels,p) for p in sorted(previous-reachable)],
                painted=sorted(previous&painted),
                additional=sorted(painted-previous))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('receipt',type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source,json.loads(args.receipt.read_bytes()))))
