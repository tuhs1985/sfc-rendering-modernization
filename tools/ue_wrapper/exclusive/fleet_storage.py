"""Bounded, lossless post-exit storage for the passive fleet diagnostic only."""
import hashlib
import json
import zlib
from struct import error as struct_error

PREFIX=b'SFCROW64'
CURRENT=b'SFCROW65'
PREFIXES=(PREFIX,CURRENT)
OWNERS=256
SCENES=32768
SCENE_SIZE=80+8*OWNERS+6*160
DRAWS=2097152
MODELS=262144
POSE_BYTES=64*1024**2
PACKED_BYTES=64*1024**2
# Preserve the established evidence allowance for the parent diagnostic.
RESERVATION=544*1024**2+POSE_BYTES+PACKED_BYTES
MANIFEST='fleet-storage.json'
SIZES={'outer-scenes':(SCENES,SCENE_SIZE,len(PREFIX)),
       'model-draws':(MODELS,168,0),'owner-draws':(DRAWS,128,0)}


def extent(name,size):
    maximum,stride,prefix=SIZES[name]
    count,extra=divmod(size-prefix,stride)
    if extra or not 0<=count<=maximum or (not count and name!='model-draws'):
        raise ValueError('Invalid extent for '+name)
    return count


def store(folder,scenes,draws,models,*,limit=PACKED_BYTES):
    """Attempt each source once even if another filled up, changed, or failed.

    Freeze the smaller independent model stream before the large draw journal.
    A retained prefix remains available for diagnosis and never qualifies a run.
    """
    readers={'outer-scenes':scenes,'owner-draws':draws,'model-draws':models}
    index=folder/MANIFEST
    if index.exists() or any((folder/(k+ext)).exists() for k in SIZES for ext in ('.bin','.bin.z')):
        raise FileExistsError('Refusing to overwrite recorded evidence')
    streams={}
    errors={}
    version=65
    remaining=min(limit,PACKED_BYTES)
    for name in SIZES:
        try:
            data,stats=readers[name]()
            count=extent(name,len(data))
            if name=='outer-scenes':
                if not data.startswith(PREFIXES):
                    raise ValueError('Wrong scene record version')
                version=65 if data.startswith(CURRENT) else 64
            packed=zlib.compress(data,1)
            if len(packed)>remaining:
                raise ValueError('Compressed evidence limit exceeded')
            remaining-=len(packed)
            with (folder/(name+'.bin.z')).open('xb') as output:
                if output.write(packed)!=len(packed):
                    raise OSError('Short evidence write')
            streams[name]=dict(stats,records=count,bytes=len(data),packed=len(packed),
                               sha256=hashlib.sha256(data).hexdigest())
            del data,packed
            if any(stats.get(k) for k in ('dropped','abandoned','orphans')):
                errors[name]='Incomplete producer stream'
        except (OSError,ValueError,MemoryError,struct_error,RuntimeError) as exc:
            errors[name]=str(exc)[:200] or type(exc).__name__
    with index.open('x',encoding='utf8') as output:
        json.dump(dict(version=version,complete=not errors,streams=streams,errors=errors),output,indent=2)
    if errors:
        raise ValueError('Incomplete fleet evidence. See '+MANIFEST+' for '+', '.join(errors))
    return streams['outer-scenes']


def inspect(folder,*,partial=False):
    meta=json.loads((folder/MANIFEST).read_bytes())
    streams=meta['streams']
    if (meta['version'] not in (64,65) or set(streams)-SIZES.keys() or
            (not partial and (meta['complete'] is not True or meta['errors'] or
             set(streams)!=SIZES.keys() or any(item.get(k) for item in streams.values()
                 for k in ('dropped','abandoned','orphans')))) or
            any((folder/(key+'.bin')).exists() for key in SIZES)):
        raise ValueError('Incomplete or mixed fleet evidence')
    total=0
    for key,item in streams.items():
        # A diagnostic read can still recover another stream if one file
        # changed later. The selected file is always checked again in load().
        if (extent(key,item['bytes'])!=item['records'] or item['packed']<=0 or
                (not partial and (folder/(key+'.bin.z')).stat().st_size!=item['packed'])):
            raise ValueError('Invalid stored fleet stream')
        total+=item['packed']
    if total>PACKED_BYTES:
        raise ValueError('Oversized fleet evidence')
    return meta


def load(folder,name,*,partial=False):
    if name not in SIZES:
        raise ValueError('Unknown fleet stream')
    if not (folder/MANIFEST).exists():
        if any((folder/(key+'.bin.z')).exists() for key in SIZES):
            raise ValueError('Unsealed fleet evidence')
        data=(folder/(name+'.bin')).read_bytes()
        if name=='outer-scenes' and data.startswith(PREFIXES):
            raise ValueError('Fleet evidence cannot be relabelled as a legacy scene')
        return data
    manifest=inspect(folder,partial=partial)
    meta=manifest['streams'][name]
    path=folder/(name+'.bin.z')
    if path.stat().st_size!=meta['packed']:
        raise ValueError('Fleet stream length changed after exit')
    decoder=zlib.decompressobj()
    try:
        data=decoder.decompress(path.read_bytes(),meta['bytes']+1)
    except zlib.error as exc:
        raise ValueError('Damaged fleet stream') from exc
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or
            len(data)!=meta['bytes'] or hashlib.sha256(data).hexdigest()!=meta['sha256'] or
            (name=='outer-scenes' and not data.startswith(CURRENT if manifest['version']==65 else PREFIX))):
        raise ValueError('Fleet evidence changed after exit')
    return data
