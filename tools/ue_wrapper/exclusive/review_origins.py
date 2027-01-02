"""Post-exit only. Compare passive v65 submissions with the local model library.

This report can identify matching geometry and lifecycle relationships. It
cannot infer simulation visibility, collision, readiness or an asset from the
number of triangles. Do not use geometry keys to merge actor identities.
"""
from collections import Counter, defaultdict
import hashlib
import itertools
import json
import re
import struct
import sys

import observation as o
from draw_visibility import DETAIL, PRIMARY, require
from review_models import ROW, SIGNED, provenance
from review_startup import startup
from observe_layers import b
from verify_replay import fnv


def geometry_key(points,polygons):
    return len(points)//12,polygons,fnv(points)


def model_index(folder):
    # Use the existing MOD reader, including its per-corner part labels. Keep
    # all candidates, even if multiple mods have byte-identical point lists.
    if str(o.ROOT/'src/rendering/ue') not in sys.path:
        sys.path.insert(0,str(o.ROOT/'src/rendering/ue'))
    import prepared_break
    index=defaultdict(list)
    sources=0
    skipped=[]
    for path in sorted(folder.rglob('*.mod')):
        relative=path.relative_to(folder).as_posix()
        if (not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(folder.resolve())
                or not 44<=path.stat().st_size<=64*1024**2):
            skipped.append(relative)
            continue
        raw=path.read_bytes()
        try:
            # The plain intact reader rejects nonzero piece labels, also
            # used by backgrounds. Decode through the indexed reader first.
            variants=[]
            for level in range(65):
                try:
                    geometry,labels=prepared_break.decode(raw,level)
                except IndexError:
                    if not level:
                        raise
                    break
                if level==64:
                    raise ValueError('Unexpected LOD count')
                if len(geometry.points)>65536:
                    continue
                points=b''.join(struct.pack('<3f',*p) for p in geometry.points)
                key=geometry_key(points,len(labels))
                parts=tuple((label,len(list(group))) for label,group in itertools.groupby(labels))
                variants.append((key,(relative,level,parts)))
        except (IndexError,ValueError,struct.error,OverflowError):
            skipped.append(relative)
            continue
        if not variants:
            skipped.append(relative)
            continue
        sources+=1
        for key,metadata in variants:
            index[key].append(metadata)
    return sources,skipped,index


def candidates(index,key,span=None):
    result=[]
    for name,lod,parts in index.get(key,()):
        if span is not None:
            piece,first,count,total=span
            if (not 0<=piece<len(parts)==total or parts[piece]!=(piece,count) or
                    [p[0] for p in parts]!=list(range(total)) or
                    sum(n for _,n in parts[:piece])!=first):
                continue
        result.append([name,lod])
    return result


def mesh_keys(folder,assets):
    rows={}
    for asset in assets:
        revision=asset['revision']
        packet=(folder/'gate'/f'LIVE-SCENE-001-asset-{revision}.bin').read_bytes()
        require(hashlib.sha256(packet).hexdigest()==asset['mesh_sha256'],'Mesh changed since review')
        vertices,polygons=struct.unpack_from('<II',packet,16*4)
        points=packet[256:256+12*vertices]
        require(len(points)==12*vertices,'Truncated positions')
        rows[asset['owner'],revision]=geometry_key(points,polygons)
    return rows


def pending_geometry(raw,references,index):
    """Local candidates explain a pending draw but never supply its missing revision."""
    counts=Counter()
    unresolved={}
    for row in DETAIL.iter_unpack(raw):
        if row[2]!=PRIMARY or row[4]:
            continue
        if not row[7]&8:
            counts['no_signature']+=1
            continue
        key=row[9]&0xffffffff,row[9]>>32,row[10]
        owner,frame=row[3],row[1]
        refs=references.get((owner,key),())
        counts['matches_saved' if len(refs)==1 else 'ambiguous' if refs else 'unmatched']+=1
        if not refs:
            if (owner,key) not in unresolved:
                unresolved[owner,key]=dict(owner=owner,first=frame,calls=0,vertices=key[0],
                    polygons=key[1],position_fnv64=f'{key[2]:016x}',matches=candidates(index,key))
            item=unresolved[owner,key]
            item['calls']+=1
            item['last']=frame
    return dict(counts),list(unresolved.values())


def fragment_groups(observations,matched):
    """Group direct child evidence only after the raw journal proved adjacency and pose."""
    passes={'indexed':{},'overlay':{}}
    for sample in observations:
        if sample['route']=='alternate':
            continue
        items=passes[sample['route']]
        child=sample['child_epoch']
        require(child and child not in items,'Duplicate or changing fragment identity')
        items[child]={k:v for k,v in sample.items() if k!='route'}
    require(passes['indexed']==passes['overlay'] and
            sum(v['calls'] for v in passes['indexed'].values())==matched,
            'Incomplete or mismatched fragment pairs')
    groups={}
    for child,item in sorted(passes['indexed'].items()):
        piece,_,_,declared=item['range']
        # A parent can submit several independent pieces. Do not assume all
        # declared parts are visible, or collapse children with the same mesh.
        key=item['parent'],item['position_fnv64'],item['vertices'],item['polygons'],declared
        g=groups.setdefault(key,dict(parent=item['parent'],parent_name=item['parent_name'],
            first=item['first'],last=item['last'],pairs=0,declared_pieces=declared,
            visible_pieces=[],children=[]))
        g['first']=min(g['first'],item['first'])
        g['last']=max(g['last'],item['last'])
        g['pairs']+=item['calls']
        g['children'].append(child)
        if piece not in g['visible_pieces']:
            g['visible_pieces'].append(piece)
    return list(groups.values())


def examine(folder,review,library):
    known=mesh_keys(folder,review['assets'])
    sources,skipped,index=model_index(library)
    exact=sum(bool(candidates(index,k)) for k in known.values())
    names={a['owner']:a['ship'] for a in review['assets']}
    models=Counter()
    unsigned=Counter()
    spans={}
    references=defaultdict(set)
    for (owner,revision),k in known.items():
        references[owner,k].add(revision)
    pending,unmatched=pending_geometry(o.storage.load(folder,'owner-draws'),references,index)
    for row in ROW.iter_unpack(o.storage.load(folder,'model-draws')):
        route,n,bits=row[3:6]
        if not bits&SIGNED:
            unsigned['named' if bits&4 else 'alternate' if route==4 else 'unknown']+=1
            continue
        vertices,total,parent,piece,first,pieces,digest,child=provenance(row[-1],n,route)
        span=(piece,first,n,pieces) if child else None
        group=route,(vertices,total,digest),span,parent,child
        models[group]+=1
        spans.setdefault(group,[row[1],row[1]])[1]=row[1]
    observations=[]
    for (route,key,span,parent,child),count in sorted(models.items()):
        matches=candidates(index,key,span)
        first_frame,last_frame=spans[route,key,span,parent,child]
        observations.append(dict(route={4:'alternate',5:'indexed',6:'overlay'}[route],calls=count,
                                 vertices=key[0],polygons=key[1],position_fnv64=f'{key[2]:016x}',
                                 range=span,child_epoch=child,parent=parent,first=first_frame,last=last_frame,
                                 parent_name=names.get(parent),matches=matches))
    require(sum(models.values())+sum(unsigned.values())==review['models']['calls'] and
            sum(pending.values())==review['admission']['missing_revision'],'Unaccounted submissions')
    matched=review['models'].get('origins',{}).get('matched_pairs',0)
    fragments=fragment_groups(observations,matched)
    return dict(probe=folder.name,local_models=sources,skipped=skipped,captures=len(known),
                positions_exact=exact,missing_revision=pending,unsigned=dict(unsigned),
                pending_without_capture=unmatched,fragment_groups=fragments,
                submissions=observations,visibility_proven=False,suppression_allowed=False)


if __name__=='__main__':
    if len(sys.argv)!=2 or not re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]):
        raise SystemExit('Usage: review_origins.py <in-game folder name>')
    folder=o.ROOT/'artifacts/remix-runtime/runs'/sys.argv[1]
    print(json.dumps(examine(folder,startup(folder),b.TEST/'Assets/Models'),indent=2))
