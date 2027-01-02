"""Independent mirror evidence for the last additive draw only, never a ship selector."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct

import pause_survey as pause
from review_terminal import SIGNATURE, VIEWS, classify

RECORD=struct.Struct('<25I')
PIXELS=1920*1080
SAMPLES=PIXELS*8


def decode(data,items):
    if not 0<len(items)<=pause.LIMIT or len(data)!=RECORD.size*len(items):
        raise ValueError('Different mirror and pause stream lengths')
    out=[]
    for row,base in zip(RECORD.iter_unpack(data),items,strict=True):
        ordinal,attempt,draw,flags,errors,checked,mismatch,changed,lit=row[:9]
        if (ordinal!=base['ordinal'] or flags not in (0,1,3,7) or not ordinal or
                bool(draw)!=(attempt>=2) or (flags and not draw) or
                (flags!=7 and any(row[5:])) or errors>32):
            raise ValueError('Corrupt foreground status')
        if not base['overflow'] and (draw>len(base['draws']) or
                (base['state']=='ready' and base['draws'].count(SIGNATURE)!=attempt)):
            raise ValueError('Invalid draw index or signature count')
        counts={k:row[9+j*4:13+j*4] for j,k in enumerate(VIEWS)}
        if (flags==7 and (checked!=SAMPLES or mismatch>checked or
                max(changed,lit)>PIXELS or any(max(v[:3])>96 or v[3]>min(128*48,changed)
                                             for v in counts.values()))):
            raise ValueError('Invalid mirror counters')
        if base['state']!='ready' or base['overflow']:
            state='unavailable'
        elif errors:
            state='rejected'
        elif attempt<2:
            state='no_candidate' if classify(base)=='early_only' else 'other_sequence'
        elif (attempt!=2 or draw!=len(base['draws']) or base['draws'][-1]!=SIGNATURE):
            state='not_terminal'
        elif flags!=7:
            state='unmeasured'
        else:
            if (counts['hidden'][1]!=base['scores'][0] or counts['normal'][1]!=base['scores'][5]):
                raise ValueError('Inconsistent resolved image observation')
            state='mismatch' if mismatch else 'exact'
        out.append(dict(ordinal=ordinal,state=state,errors=errors,checked=checked,
                        mismatch=mismatch,changed=changed,lit=lit,counts=counts))
    return out


def localized(item,key):
    """Require an independent mark over black and an actual newly visible word."""
    if item['state']!='exact' or not item['lit'] or key not in VIEWS:
        return False
    pre,post,black,changed=item['counts'][key]
    # At most two probe pairs share a pixel on one row.
    return (pre<=24 and post>=64 and black>=64 and 2*changed>=post-pre
            and all(v[2]<=24 for k,v in item['counts'].items() if k!=key))


def report(data,items,pid,thread):
    rows=decode(data,items)
    return dict(pid=pid,thread=thread,sha256=hashlib.sha256(data).hexdigest(),
                record_bytes=RECORD.size,records=len(rows),
                states=dict(Counter(i['state'] for i in rows)),
                failures=dict(Counter(str(i['errors']) for i in rows if i['errors'])),
                write_intent_known=False,can_replace=False)


class Results(pause.Channel):
    name_pattern=re.compile(r'Local\\SFCInk_[a-f0-9]{32}\Z')
    size=64+RECORD.size*pause.LIMIT
    version=54


class Survey(pause.Survey):
    def __init__(self):
        super().__init__()
        try:
            self.ink=Results(self.name.replace('SFCLayer_','SFCInk_'),create=True)
        except BaseException:
            self.close()
            raise

    def close(self):
        if getattr(self,'ink',None):
            self.ink.close()
            self.ink=None
        super().close()

    def collect(self,folder,pid,offers,*,fixture=False):
        route=super().collect(folder,pid,offers,fixture=fixture)
        self.ink.validate()
        producer,thread,count,failed,*unused=struct.unpack('<8I',self.ink.read(32,32))
        if (producer!=pid or thread!=route['thread'] or failed or any(unused) or
                not 0<count<=pause.LIMIT or count!=route['pause']['samples']):
            raise ValueError(f'Mirror binding or records missing. Count {count}, failure {failed}')
        data=self.ink.read(64,count*RECORD.size)
        with (Path(folder)/'ink-counts.bin').open('xb') as f:
            f.write(data)
        route['ink']=report(data,originals(Path(folder)),pid,thread)
        return route


def originals(folder):
    rows=[pause.layers.Packet(*r) for r in pause.layers.ROW.iter_unpack((folder/'layer-route.bin').read_bytes())]
    return pause.decode((folder/'pause-counts.bin').read_bytes(),rows)
