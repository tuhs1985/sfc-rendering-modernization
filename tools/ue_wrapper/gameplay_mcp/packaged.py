"""Read the sealed synthetic paired-window control. Never treat a patch as a full screenshot."""
import base64
import binascii
import json
import secrets
import struct
import zlib

from . import catalog
from .recording import paired_delivery as timing, require
from .transport import response

SOURCE = 'packaged-first'
POINTS = ((331,248),(955,500),(1503,758),(1798,946),(0,0),(1919,0),(1919,1079),(0,1079))
SIDE = 192
HEADER = struct.Struct('<4I4Q16i')
PITCH = SIDE*4
STRIDE = HEADER.size+PITCH*SIDE


def patch_png(pixels):
    """Losslessly wrap the original top-left RGBA rows. No padding or interpolation."""
    def chunk(tag,body):
        return (struct.pack('>I',len(body))+tag+body+
                struct.pack('>I',binascii.crc32(tag+body)))
    require(len(pixels)==PITCH*SIDE)
    lines = b''.join(b'\0'+pixels[i:i+PITCH] for i in range(0,len(pixels),PITCH))
    data = (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',SIDE,SIDE,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(lines))+chunk(b'IEND',b''))
    return base64.b64encode(data).decode('ascii')


def review(files):
    require(catalog.signature(files)==catalog.APPROVED[SOURCE].digest)
    run = json.loads(files['session.json'])
    frame_data = files['image-timing.bin']
    trace = files['delivery.bin']
    pointer = files['user/Saved/pointer.bin']
    saved = json.loads(files['delivery.json'])
    hz = saved['frequency']
    metrics = timing.analyze(frame_data,trace,run['final'],hz)
    require(run['passed'] and run['mode']=='first' and run['extent']==[1920,1080]
            and run['native_exit']==run['host_exit']==0 and metrics==run['delivery']==saved
            and metrics['fixture'] and metrics['complete'] and not metrics['unresolved']
            and metrics['host_releases']==metrics['native_releases']==len(POINTS)==run['checked_points']
            and len(pointer)==STRIDE*len(POINTS) and metrics['markers']==metrics['unique']
            and not metrics['drops'] and not metrics['pending'] and not metrics['unmatched']
            and not run['final']['held'] and not run['final']['inputError'])
    timeline = {}
    for n,row in enumerate(timing.ROW.iter_unpack(frame_data)):
        _,_,_,_,_,_,source,serial = row
        enter,_,host,_,shown,_,_,pixel = timing.DETAIL.unpack_from(trace,timing.HEAD.size+n*timing.DETAIL.size)
        require(serial==source==n+1 and 0<enter<shown and host)
        timeline[source] = dict(image=source,qpc=shown,entered=enter,ue_frame=host,
                                releases=(pixel>>16)&255)
    require(len(timeline)==metrics['unique'])
    events = {}
    for j,expected in enumerate(POINTS):
        offset = j*STRIDE
        tag,version,fmt,kind,down,src,seen,still,*v = HEADER.unpack_from(pointer,offset)
        x,y,px,py,tx,ty,nx,ny,dx,dy,w,h,cw,ch,dpi,other = v
        require((tag,version,fmt,kind)==(0x31525053,1,28,1) and src==seen and src in timeline
                and src not in events and timeline[src]['qpc']<=down and 0<=still<=down
                and expected==(px,py)==(tx,ty)==(nx,ny) and dx==dy==0
                and (w,h)==(cw,ch)==(1920,1080) and dpi==other==96
                and x==min(max(px-SIDE//2,0),w-SIDE) and y==min(max(py-SIDE//2,0),h-SIDE))
        rgba = pointer[offset+HEADER.size:offset+STRIDE]
        if py==0:
            both = files[f'corners-{src}.rgba']
            start = 0 if px==0 else PITCH
            require(len(both)==PITCH*SIDE*2 and
                    rgba==b''.join(both[t:t+PITCH] for t in range(start,len(both),PITCH*2)))
        sent,_,_,_ = timing.ACTION.unpack_from(trace,timing.HOST+timing.ACTION.size*j)
        ack,_,prior,_ = timing.ACTION.unpack_from(trace,timing.NATIVE+timing.ACTION.size*j)
        # This sealed, unbroken recording has an ordered release stamp on every returned frame.
        after = timeline.get(prior+1)
        require(src<=prior and prior in timeline and timeline[prior]['releases']==j and
                after and after['releases']==j+1 and down<=sent<=ack<=after['entered'])
        events[src] = (dict(ordinal=j+1,seen=src,point=expected,origin=[x,y],routed=[tx,ty],
                           native=[nx,ny],press_qpc=down,host_release_qpc=sent,native_release_qpc=ack,
                           marked_response=prior+1,response_qpc=after['qpc'],
                           release_to_present_ms=round(1000*(after['qpc']-sent)/hz,4)),rgba)
    return metrics,timeline,events


class Packaged:
    def __init__(self):
        run,files = catalog.snapshot(SOURCE)
        self.session = secrets.token_hex(12)
        self.run = run
        self.delivery,self.timeline,self.events = review(files)

    def info(self):
        return dict(session=self.session,source=SOURCE,mode='recorded',arm=self.run.arm,
                    control=False,live=False,gameplay=False,mcp_commands=False,mission=None,
                    extent=[1920,1080],patches=list(self.events),complete_frames=False,
                    frequency_hz=self.delivery['frequency'],freshness='archived',
                    stage='Packaged UE test pattern and recorded pointer patches')

    def answer(self,name,args):
        common = self.info()
        if name=='get_trial_report':
            return response(dict(common,points=[ev for ev,_ in self.events.values()],
                                 delivery=self.delivery,first_offer_frame=None,
                                 limitation='Marker confirms release count. No game-state or scanout evidence.'))
        if name=='get_performance' and 'frame' not in args:
            return response(dict(common,delivery=self.delivery))
        if name not in ('get_game_frame','get_performance'):
            return response(dict(common,status='unavailable',reason='No gameplay, camera or ships in this fixture.'))
        frame = args.get('image',args.get('frame'))
        if frame not in self.timeline:
            return response(dict(common,status='unavailable',image=frame,pixels=None,reason='No such image.'))
        common.update(self.timeline[frame])
        if name=='get_performance':
            return response(dict(common,status='observed'))
        if frame not in self.events:
            return response(dict(common,status='unavailable',pixels=None,reason='No pixels saved at this exact source.'))
        event,tile = self.events[frame]
        result = response(dict(common,**event,status='observed',pixels='patch',
                               patch_extent=[SIDE,SIDE],orientation='top-left'))
        result['content'].append(dict(type='image',mimeType='image/png',data=patch_png(tile)))
        return result
