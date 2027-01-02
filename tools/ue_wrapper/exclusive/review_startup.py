"""Verify native first draws against the saved mesh and the older pose reader.

Post-exit only. A matching pose later in the mission never fills a missing frame.
"""
import hashlib
import json
import re
import sys

from observation import ROOT,read_poses,rows,storage
from review_observation import audit
from draw_visibility import journal,model,require,PRIMARY,PUBLISHED
from review_geometry import crosscheck,indexed
from analyze_live_camera import native_matrix
from mesh_decode import decode_mesh


def appearance(scenes,poses,owner,revision,frame,hz):
    draws=[f for f,ids,_ in scenes if ids.get(owner,0)&4]
    captured=[f for f in draws if f.frame==frame]
    require(len(captured)==1,'Expected one primary scene at mesh capture')
    first=draws[0]
    ready=next((p for p in poses if any((i['owner_epoch'],i['revision'])==(owner,revision)
                                         for i in p['instances'])),None)
    offered={p['frame'] for p in poses}
    before=[f for f in draws if f.frame>=frame and (not ready or f.frame<ready['frame'])]
    missing=sum(f.frame not in offered for f in before)
    require(not ready or ready['frame']>=frame,'Asset published before its capture')
    # v61 timestamps the first primary in the scene, not necessarily this owner.
    # Enclose the unknown per-owner instant between that callback and close.
    delay=[round((ready['offered']-t)*1000/hz,4) for t in
           (captured[0].finish,captured[0].draw)] if ready else None
    return dict(owner=owner,revision=revision,first_scene=first.seq,first_frame=first.frame,
                capture_frame=frame,capture_scene=captured[0].seq,
                first_ready_frame=ready['frame'] if ready else None,offer_delay_range_ms=delay,
                no_pose_packet=missing,omitted_from_packet=len(before)-missing)


def opening(hz,draw,staged,sent,ready):
    # An offer timestamp is a source clock, never completion of decoding or
    # rendering. Signed differences allow an offer earlier in the same scene.
    def elapsed(a,b):
        return None if a is None or b is None else round((b-a)*1000/hz,4)
    published=sent[1] if sent else None
    return dict(first_list=staged[0] if staged else None,first_publication=sent[0] if sent else None,
                to_publication_ms=elapsed(draw,published),to_ready_offer_ms=elapsed(draw,ready),
                publication_to_ready_ms=elapsed(published,ready))


def startup(folder):
    status=audit(folder)
    summary=status['outer']
    raw=storage.load(folder,'outer-scenes')
    scenes=list(rows(raw))
    poses=list(read_poses(folder/'zoom-poses.bin'))
    direct,first_list,first_sent,meshes={},{},{},{}
    entries=None
    if 'draws' in summary:
        details=storage.load(folder,'owner-draws')
        entries=journal(raw,details)
        for f,_,_,calls,staged,end in journal(raw,details):
            for c in staged.values():
                first_list.setdefault((c.owner,c.revision),(f.frame,c.tick))
                if end.outcome==PUBLISHED:
                    first_sent.setdefault((c.owner,c.revision),(f.frame,end.tick))
            for call in calls:
                if call.kind==PRIMARY and call.revision:
                    key=(call.owner,call.revision)
                    direct.setdefault(key,(f.seq,call))
    assets=[]
    for file in sorted((folder/'gate').glob('LIVE-SCENE-001-asset-*.bin')):
        match=re.fullmatch(r'LIVE-SCENE-001-asset-([1-9][0-9]*)\.bin',file.name)
        require(match,'Unexpected asset file')
        revision=int(match[1])
        packet=file.read_bytes()
        refs=file.with_suffix('.json').read_bytes()
        mesh=decode_mesh(packet,refs)
        h=mesh['header']
        owner,thread,frame=h[4:7]
        require(thread==summary['thread'],'Unexpected mesh capture thread')
        key=owner,revision
        meshes[key]=indexed(mesh,packet)
        report=appearance(scenes,poses,owner,revision,frame,summary['hz'])
        native=native_matrix(h[30:47])
        ready=next((i for p in poses for i in p['instances']
                    if (i['owner_epoch'],i['revision'])==(owner,revision)),None)
        report.update(mesh_sha256=hashlib.sha256(packet).hexdigest(),
                      references_sha256=hashlib.sha256(refs).hexdigest(),
                      ship=json.loads(refs)['model_filename'].replace('\\','/').split('/')[-1],
                      capture_position=[row[3] for row in native[:3]],
                      matches_first_prepared=native==ready['model'] if ready else None)
        if 'draws' in summary:
            first=direct.get(key)
            report['matches_direct']=bool(first and first[0]==report['capture_scene'] and
                tuple(value for row in native for value in row)==model(first[1].pose))
            if report['matches_direct']:
                offered=next((p['offered'] for p in poses if p['frame']==report['first_ready_frame']),None)
                report['opening']=opening(summary['hz'],first[1].tick,first_list.get(key),first_sent.get(key),offered)
        assets.append(report)
    require(assets,'No captured intact ships to compare')
    return dict(probe=folder.name,assets=assets,admission=summary.get('draws'),
                models=summary.get('models'),display=status['display'],
                geometry=crosscheck(meshes,scenes,poses,entries),
                visibility_proven=False,suppression_allowed=False)


if __name__=='__main__':
    if len(sys.argv)!=2 or not re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]):
        raise SystemExit('Usage: review_startup.py <in-game folder name>')
    print(json.dumps(startup(ROOT/'artifacts/remix-runtime/runs'/sys.argv[1]),indent=2))
