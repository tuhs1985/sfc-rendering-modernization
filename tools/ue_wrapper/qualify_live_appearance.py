"""Bounded, single-process live control/pixel proof. Never launches SFC."""
import argparse,ctypes,json,mmap,os,struct,subprocess,sys,time,uuid,hashlib
from ctypes import wintypes
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src/rendering/ue'))
from appearance_profile import defaults,save_atomic,load
from qualify import runtime_exe
HEADER=256;LIMIT=65536;SLOT=LIMIT+32;BYTES=HEADER+2*SLOT

class Channel:
    def __init__(self):
        token=uuid.uuid4().hex;self.name='Local\\SFCUEAppearance-'+token
        self.map=mmap.mmap(-1,BYTES,tagname=self.name,access=mmap.ACCESS_WRITE);self.revision=0
        struct.pack_into('<8I',self.map,0,0x31414c55,1,BYTES,os.getpid(),*(int(token[n:n+8],16) for n in range(0,32,8)))
    def word(self,offset):return struct.unpack_from('<I',self.map,offset)[0]
    def publish(self,profile,corrupt=False):
        raw=json.dumps(profile,separators=(',',':')).encode();assert len(raw)<=LIMIT
        self.revision+=1;offset=HEADER+(self.revision%2)*SLOT;checksum=2166136261
        for b in raw:checksum=((checksum^b)*16777619)&0xffffffff
        struct.pack_into('<3I',self.map,offset,self.revision*2+1,len(raw),checksum^(1 if corrupt else 0))
        self.map[offset+32:offset+32+len(raw)]=raw
        ctypes.windll.kernel32.FlushProcessWriteBuffers()
        struct.pack_into('<I',self.map,offset,self.revision*2);struct.pack_into('<I',self.map,32,self.revision)
        return self.revision
    def close(self):self.map.close()

def close_window(process):
    """Close only this fixture's windows; Escape is the existing UE exit route."""
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    windows=[]
    @callback
    def visit(hwnd,_):
        pid=wintypes.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value==process.pid:windows.append(hwnd)
        return True
    if not user.EnumWindows(visit,0) or not windows:raise RuntimeError('Fixture has no accessible top-level window for normal close; pid='+str(process.pid))
    for hwnd in windows:
        pid=wintypes.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value==process.pid:user.PostMessageW(hwnd,0x10,0,0)
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        # SFCInspectionMode explicitly supports Escape; keep messages scoped to
        # owned windows, without global input or affecting another application.
        for hwnd in windows:
            pid=wintypes.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
            if pid.value==process.pid:
                user.PostMessageW(hwnd,0x100,0x1b,0);user.PostMessageW(hwnd,0x101,0x1b,0)
        process.wait(timeout=15)


def run(exe,scene,output,initial_profile=None):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    channel=Channel();profile=load(initial_profile) if initial_profile else defaults();path=output/'launch.json';save_atomic(path,profile);launch_bytes=path.read_bytes()
    process=None;report={'cases':[]};images={}
    try:
        args=[str(runtime_exe(exe)),'-windowed','-ResX=640','-ResY=360','-nosound','-nolog','-SFCDiagnostics','-SFCLiveAppearanceCheck',f'-SFCScene={scene.resolve()}',f'-SFCOutput={output}',f'-SFCAppearance={path}',f'-SFCAppearanceLive={channel.name}']
        log=(output/'process.log').open('wb');process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
        base=profile['values']
        cases=[('initial',{},1),('exposure',{'exposure':1},1),
            ('surface',dict({'metallic':1,'specular':.1},**({} if base['roughness_map_enabled'] else {'roughness':.05})),1),
            ('filter',{'filter':'Nearest'},1),
            ('dark',{'light0_enabled':False,'light1_enabled':False},1),
            ('sky',{'light0_enabled':False,'light1_enabled':False,'sky_enabled':True,'sky_intensity':.3},1),
            ('point',{'light0_type':'Point','light0_intensity':5000,'light0_x':-300,'light0_y':-300,'light0_z':100,'light1_enabled':False},1),
            ('locked',{'roughness_map_invert':not base['roughness_map_invert']},2),('checksum',{'exposure':3},2),
            ('restore',{'gamma':.8,'contrast':1.2,'exposure':.5},1),('invalid',{'gamma':-1},2)]
        for name,changes,state in cases:
            values=dict(base,**changes);candidate={'schema_version':1,'values':values};revision=channel.publish(candidate,corrupt=name=='checksum')
            deadline=time.monotonic()+(90 if revision==1 else 15)
            # CreateBitmap without an extension uses UE's five-digit suffix.
            photo=output/f'live-{revision}00000.bmp';stats=output/f'live-{revision}.json'
            while True:
                if process.poll() is not None:raise ValueError('Renderer exited during live updates')
                if channel.word(36)==revision and channel.word(40)==state and photo.exists() and stats.exists():break
                if time.monotonic()>deadline:raise ValueError(f'Live update {name} not acknowledged/read back; status={channel.word(40)}, ack={channel.word(36)}, files={list(output.glob("live*"))}')
                time.sleep(.01)
            with Image.open(photo) as image:images[name]=np.asarray(image.convert('RGB')).copy()
            receipt=json.loads(stats.read_text(encoding='utf-8-sig'));report['cases'].append(dict(name=name,revision=revision,status=state,receipt=receipt,pixel_sha256=hashlib.sha256(images[name].tobytes()).hexdigest()))
            if name=='checksum':
                struct.pack_into('<I',channel.map,32,revision-1);time.sleep(.1)
                if channel.word(36)!=revision:raise ValueError('Stale publication replaced current receipt')
        baseline=images['initial'];mask=np.any(baseline>5,axis=2)
        if images['exposure'][mask].mean()<=baseline[mask].mean():raise ValueError('Live exposure did not brighten pixels')
        for name,reference in [('surface','initial'),('filter','initial'),('restore','initial')]:
            changed=int(np.any(abs(images[name].astype(int)-images[reference].astype(int))>2,axis=2).sum())
            if changed<50:raise ValueError('Live setting did not change pixels: '+name)
            report.setdefault('pixel_changes',{})[name]=changed
        if images['dark'][mask].mean()>=baseline[mask].mean()*.2:raise ValueError('Live light disable did not darken ship')
        for name in ('sky','point'):
            if images[name][mask].mean()<images['dark'][mask].mean()+5:raise ValueError('Live light creation had no illumination: '+name)
        for name,reference in [('locked','point'),('checksum','point'),('invalid','restore')]:
            # The pinned SDR tonemapper dithers by up to two byte levels even
            # with grain/AA off; live-02 measured that unchanged-frame bound.
            if np.abs(images[name].astype(int)-images[reference].astype(int)).max()>2:raise ValueError('Rejected update changed last-good pixels beyond measured SDR dither: '+name)
        counters=[tuple(x['receipt'][k] for k in ('asset_builds','image_builds','material_builds')) for x in report['cases']]
        if len(set(counters))!=1:raise ValueError('Live updates rebuilt model/textures/materials')
        struct.pack_into('<I',channel.map,48,1);deadline=time.monotonic()+5
        while channel.word(40)!=3 and time.monotonic()<deadline:time.sleep(.01)
        if channel.word(40)!=3 or process.poll() is not None:raise ValueError('Control stop interrupted renderer')
        if path.read_bytes()!=launch_bytes:raise ValueError('Live tuning changed launch snapshot')
        (output/'observations.json').write_text(json.dumps(report,indent=2))
        close_window(process);log.close()
        if process.returncode:raise ValueError('Normal renderer close failed')
        report.update(result='UE_LIVE_APPEARANCE_QUALIFIED',launch_unchanged=True,maps_at_launch=base['roughness_map_enabled'],stale_ignored=True,disconnect_preserves_renderer=True,resource_builds=counters[0],normal_exit=True)
        (output/'qualified.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    finally:
        if process and process.poll() is None:process.terminate();process.wait(timeout=10)
        channel.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','output'):p.add_argument(name,type=Path)
    p.add_argument('--profile',type=Path)
    a=p.parse_args();run(a.exe,a.scene,a.output,a.profile)
