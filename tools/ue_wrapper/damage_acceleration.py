"""Optional acceleration scoped to one isolated offline hull worker."""
import os

_enabled=False
_device=None
_status='cpu'


def enable():
    global _enabled
    _enabled=os.name=='nt' and os.environ.get('SFC_DAMAGE_CPU_ONLY')!='1'


def status():
    return _status


def _disable(error):
    global _enabled,_device,_status
    _enabled=False
    _device=None
    _status='cpu-fallback: '+type(error).__name__


def _get():
    global _device,_status
    if _device is None:
        from damage_compute import Device
        device=Device()
        device.verify()
        _device=device
        _status='opencl'
    return _device


def visibility(xyz,points,ids,n,cpu):
    if _enabled and n==96 and 256<=len(points)<=65536 and 0<len(xyz)<=65536:
        try:
            return _get().visibility(xyz,points,ids,n,cpu)
        except Exception as exc:
            _disable(exc)
    return cpu(xyz,points,ids,n)


def rasterize(pack,normals,xyz,charts,density,support,frame,cpu):
    if (_enabled and frame and normals is not None and 1<=len(pack.stamps)<=16
            and 256<=len(xyz)<=65536 and len(charts['charts'])<=192
            and all(a.shape[:2]==(256,256) for s in pack.stamps.values() for a in s.tiers)):
        try:
            device=_get()
            device.ensure_pack(pack)
            return device.raster(pack,normals,xyz,charts,density,support,
                                 by_chart=True,fit=True,frame=frame)
        except Exception as exc:
            # Reference placement retries bad candidates, including those
            # detected during CPU repair. These are not device failures.
            if isinstance(exc,ValueError) and str(exc) in (
                    'Degenerate stamp frame','Atlas overflow','Oversized atlas face','Empty atlas'):
                raise
            _disable(exc)
    return cpu(xyz,charts,density,support,by_chart=True,fit=True,frame=frame)
