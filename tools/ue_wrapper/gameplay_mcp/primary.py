"""005 captures record model calls outside the sealed offer. Preserve every placement."""
from bisect import bisect_left
import json
import math
import sys
import struct
from types import SimpleNamespace

from . import catalog
from .recording import camera, page, require, rows

EXCLUSIVE = catalog.ROOT/'tools/ue_wrapper/exclusive'
if str(EXCLUSIVE) not in sys.path:
    sys.path.insert(0,str(EXCLUSIVE))
import draw_visibility as dv
import fleet_storage as storage
import layer_survey as survey
import review_models as models

# Only the compact reported fields survive the ordered journal check.
SHIP = struct.Struct('<3I68s')
PIECE = struct.Struct('<QI2I68s')


class Snapshot:
    """Provide the storage verifier only the sealed input bytes, never a filesystem path."""
    def __init__(self, files):
        self.files = files

    def __truediv__(self,name):
        raw = self.files.get(name)
        return SimpleNamespace(exists=lambda:raw is not None,read_bytes=lambda:raw,
                               stat=lambda:SimpleNamespace(st_size=len(raw)))


class NativeIntervals:
    """Bind a complete primary scene to a bounded route, never to a guessed output image."""
    def __init__(self, files, route, pid, thread, hz, images, offers):
        raw = files['layer-route.bin']
        require(json.loads(files['layer-route.json'])==route and route['hz']==hz
                and route['pid']==pid and route['thread']==thread and thread
                and not (route['fixture'] or route['discarded'] or route['other_thread_events']))
        checked = survey.analyze(raw,[p['offered'] for p in offers.values()],hz)
        require(all(route[k]==v for k,v in json.loads(json.dumps(checked)).items()))
        self.routes = [survey.Packet(*r) for r in survey.ROW.iter_unpack(raw)]
        self.ends = [r.end for r in self.routes]
        self.stamps = [row[0] for row in images]
        self.last = -1
        require(len(self.stamps)==len(self.routes)+1)
        for i,r in enumerate(self.routes):
            require(self.stamps[i]<r.end<=self.stamps[i+1] and
                    (not r.first or self.stamps[i]<r.first<=r.end))

    def bind(self, header, cams, offer):
        i = bisect_left(self.ends,header.finish)
        require(self.last<i<len(self.routes) and not header.faults and cams['draw'] is not None
                and cams['begin']==cams['draw']==cams['end'])
        r = self.routes[i]
        require(self.stamps[i]<header.start<=r.first<=header.draw<=header.finish<=r.resolve
                and survey.paired(r) and r.stage==10 and r.matched and r.scene_checks)
        if offer:
            require(r.first<=offer['offered']<=header.finish)
        self.last = i
        return dict(ordinal=r.ordinal,start_qpc=self.stamps[i],end_qpc=self.stamps[i+1],
                    resolve_qpc=r.resolve,draw_callbacks=r.draws)


def placements(fleet,row):
    """One item per submission, even for duplicate owners and incomplete transforms."""
    view = row['pose']
    for i in range(row['count']):
        owner,revision,ordinal,raw = SHIP.unpack_from(fleet.ships,row['byte']+i*SHIP.size)
        model = dv.model(raw)
        distance = depth = None
        if model and view:
            # Model origin transformed by the row-major view, in SFC units.
            origin = model[3::4]
            xyz = [sum(x*y for x,y in zip(view[k:k+4],origin)) for k in (0,4,8)]
            if all(map(math.isfinite,xyz)):
                distance,depth = math.hypot(*xyz),-xyz[2]
        yield owner,revision,ordinal,model,distance,depth


class Primary:
    def __init__(self, files, pid, hz, boundary, route, images, offers):
        source = Snapshot(files)
        meta = storage.inspect(source)
        outer = meta['streams']['outer-scenes']
        proof = json.loads(files['outer-scenes.json'])
        require(meta['version']==65 and outer['pid']==pid and outer['hz']==hz==proof['hz'])
        intervals = NativeIntervals(files,route,pid,proof['thread'],hz,images,offers)
        self.views = {}
        self.ships = bytearray()
        self.pieces = bytearray()
        origins = models.Origins()
        raw = storage.load(source,'model-draws')
        extra = models.ROW.iter_unpack(raw)
        cut = boundary.get('retired_frame')
        # The first draw may precede the first prepared offer. Use the separate
        # observed return and fresh epochs, not elapsed time or offer readiness.
        second = proof['first_return']['frame'] if cut else None
        if cut:
            require(cut < second <= boundary['first_intact_frames'][1])
        totals = {}
        first = None
        missing = 0
        parents = set()
        for header, _, cams, calls, _, _ in dv.journal(storage.load(source,'outer-scenes'),
                                                       storage.load(source,'owner-draws')):
            start = len(self.ships)
            debris = len(self.pieces)
            for call in calls:
                if call.kind==dv.PRIMARY:
                    if cut:
                        require((call.owner>boundary['last_epoch'])==(header.frame>cut))
                    self.ships.extend(SHIP.pack(call.owner,call.revision,call.ordinal,call.pose))
                    if not call.revision:
                        missing += 1
                if call.kind not in (dv.ALTERNATE,dv.UNRESOLVED):
                    continue
                model = next(extra,None)
                require(model and model[:3]==(call.scene,call.frame,call.ordinal) and model[6]==call.tick)
                scene,frame,ordinal,route,count,bits,_,pose,label = model
                if route<5:
                    continue
                require(route in (5,6) and bits & models.SIGNED and bits & models.MATRIX and dv.model(pose))
                origins.observe(label,route,scene,ordinal,count,pose)
                if route==5:
                    _,_,parent,index,_,_,_,child = models.provenance(label,count,route)
                    parents.add(parent)
                    if first is None:
                        first = frame
                    self.pieces.extend(PIECE.pack(child,parent,index,ordinal,pose))
            if not header.primary and debris==len(self.pieces):
                continue
            frame = header.frame
            require(frame not in self.views and (not cut or frame<=cut or frame>=second))
            mission = 2 if cut and frame>cut else 1
            summary = totals.setdefault(mission,dict(mission=mission,first_frame=frame,
                                    frames=0,positions=0,numbered_positions=0))
            summary.update(last_frame=frame)
            interval = None
            if header.primary:
                interval = intervals.bind(header,cams,offers.get(frame))
                summary.setdefault('first_interval',interval['ordinal'])
                summary['last_interval'] = interval['ordinal']
            summary['frames'] += 1
            summary['positions'] += header.primary
            summary['numbered_positions'] += header.primary if frame else 0
            self.views[frame] = dict(scene=header.seq,tick=header.draw or header.start,
                    count=header.primary,byte=start,pose=cams['draw'],piece_byte=debris,
                    native_interval=interval,
                    pieces=(len(self.pieces)-debris)//PIECE.size)
        require(next(extra,None) is None and len(self.ships)==proof['draws']['primaries']*SHIP.size)
        matches = origins.counts['matched_pairs']
        require(matches==origins.counts['indexed']==origins.counts['overlay']==len(self.pieces)//PIECE.size
                and matches==proof['models']['origins']['matched_pairs']
                and len(origins.children)==proof['models']['origins']['children'])
        require(all(self.views.get(f,{}).get('native_interval') for f in offers))
        self.summary = dict(native_intervals=len(intervals.routes),missions=list(totals.values()),primary=dict(
               numbered_positions=sum(m['numbered_positions'] for m in totals.values()),
               all_positions=len(self.ships)//SHIP.size,missing_revision=missing),
               fragments=dict(children=len(origins.children),parents=len(parents),
                              first_frame=first,matched_pairs=matches),
               scope='Native primary placements and paired debris. Excludes secondary passes and other effects.')

    def observe(self, name, args, common):
        row = self.views[args['frame']]
        common.update(scene=row['scene'])
        if name=='get_camera':
            values = row['pose']
            if values is None:
                return dict(common,status='unavailable',reason='No primary camera.')
            return dict(common,camera=camera((rows(values),rows(values[16:]),values[32:])))
        items = []
        for owner,revision,ordinal,matrix,distance,depth in placements(self,row):
            items.append(dict(kind='ship',owner=owner,revision=revision or None,ordinal=ordinal,
                              distance=distance,depth=depth,model=rows(matrix) if matrix else None,
                              visible=None,damage=None))
        for i in range(row['pieces']):
            child,parent,index,ordinal,pose = PIECE.unpack_from(self.pieces,row['piece_byte']+i*PIECE.size)
            items.append(dict(kind='fragment',parent=parent,child=str(child),piece=index,ordinal=ordinal,
                              model=rows(dv.model(pose)),visible=None,damage=None))
        items.sort(key=lambda item:item['ordinal'])
        return page(common,items,args.get('offset',0),'primary placements and paired debris')
