"""Bounded 1080p pause diagnostic. The game exports counts, never a pixel or UI command."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct

import layer_survey as layers
from live_bridge import Channel

# Probe the local contrast across strokes in the existing 128 x 48 pause word.
# The comparison is intentionally sparse. Similar artwork can produce a match.
PAIRS=((6,10),(15,20),(26,31),(37,42),(48,54),(60,65),
       (71,76),(81,86),(92,97),(103,108),(114,119),(124,119))
LINES=(*range(17,21),*range(34,38))
STRIDE=7
MAX_DRAWS=192
LIMIT=(layers.LIMIT+STRIDE-1)//STRIDE
RECORD=struct.Struct(f'<{14+MAX_DRAWS*2}I')
POSITIONS=('hidden','normal')
READY=31


def score(green):
    """Independent CPU check for archived stills only. Arguments are label-local."""
    def hit(x,gap,y):
        g=int(green(x,y))>>2
        return g>=39 and g-(int(green(gap,y))>>2)>=8
    return sum(hit(x,g,y) for y in LINES for x,g in PAIRS)


def classify(scene,before,after,display,changed):
    """A positive result is a candidate location. No detection proves absence."""
    seq=(scene,before,after,display)
    if any(not 0<=n<=96 for n in (*seq,changed)):
        raise ValueError('Invalid contrast counts')
    if any(24<n<64 for n in seq):
        return 'ambiguous'
    high=tuple(n>=64 for n in seq)
    if all(high):
        return 'scene'
    if high==(False,False,True,True) and changed>=after-before:
        return 'cpu_interval'
    if high==(False,False,False,True):
        return 'later'
    return 'ambiguous' if any(high) else 'no_signal'


def decode(data,rows):
    if not 0<len(rows)<=layers.LIMIT or len(data)!=RECORD.size*((len(rows)+STRIDE-1)//STRIDE):
        raise ValueError('Pause stream length disagrees with route')
    items=[]
    for record,row in zip(RECORD.iter_unpack(data),rows[::STRIDE],strict=True):
        ordinal,flags,count,overflow=record[:4]
        scores=record[4:14]
        if (ordinal!=row.ordinal or not ordinal or flags not in (0,1,3,7,15,READY,47)
                or count>MAX_DRAWS or (overflow and count!=MAX_DRAWS)
                or any(n>96 for n in scores) or any(record[14+2*count:])
                or (flags!=READY and any(scores))):
            raise ValueError('Corrupt pause record')
        item=dict(ordinal=ordinal,state='pending',scores=scores,overflow=overflow,
                  draws=tuple(zip(record[14:14+2*count:2],record[15:15+2*count:2],strict=True)))
        if any(not n or state&~0x807fffff for n,state in item['draws']):
            raise ValueError('Invalid scene draw description')
        if not (layers.paired(row) and row.stage==10 and row.resolves==2 and row.matched
                and (row.width,row.height)==(1920,1080)):
            item['state']='route_rejected'
        elif flags==READY:
            indexed=sum(state&1 for _,state in item['draws'])
            if count+overflow!=row.draws-2 or not indexed<=row.indexed<=indexed+overflow:
                raise ValueError('Scene draw totals changed')
            if any(state>>31 for _,state in item['draws']):
                raise ValueError('Unverified context on measured route')
            item.update(state='ready',positions=[classify(*scores[k:k+5]) for k in (0,5)])
        elif flags&32:
            item['state']='skipped'
        elif flags!=15:
            item['state']='incomplete'
        items.append(item)
    return items


def summarize(items):
    usable=[i for i in items if i['state']=='ready']
    return dict(samples=len(items),usable=len(usable),states=dict(Counter(i['state'] for i in items)),
                positions={name:dict(Counter(i['positions'][k] for i in usable))
                           for k,name in enumerate(POSITIONS)},
                truncated_draw_sequences=sum(bool(i['overflow']) for i in usable),
                write_intent_known=False,can_replace=False)


def report(data,rows,pid,thread):
    summary=summarize(decode(data,rows))
    return dict(summary,sha256=hashlib.sha256(data).hexdigest(),stride=STRIDE,
                record_bytes=RECORD.size,pid=pid,thread=thread)


class Results(Channel):
    name_pattern=re.compile(r'Local\\SFCPause_[a-f0-9]{32}\Z')
    size=64+RECORD.size*LIMIT
    version=53


class Survey(layers.Survey):
    """Bind the companion to the same random token, PID and render thread."""
    def __init__(self):
        super().__init__()
        try:
            self.results=Results(self.name.replace('SFCLayer_','SFCPause_'),create=True)
        except BaseException:
            self.close()
            raise

    def close(self):
        if getattr(self,'results',None):
            self.results.close()
            self.results=None
        super().close()

    def collect(self,folder,pid,offers,*,fixture=False):
        route=super().collect(folder,pid,offers,fixture=fixture)
        self.results.validate()
        owner,thread,count,failed,*reserved=struct.unpack('<8I',self.results.read(32,32))
        if (owner!=pid or thread!=route['thread'] or failed or any(reserved)
                or not 0<count<=LIMIT or count!=(route['records']+STRIDE-1)//STRIDE):
            raise ValueError(f'Incomplete pause binding or setup. Frames {count}, error {failed}')
        data=self.results.read(64,RECORD.size*count)
        with (Path(folder)/'pause-counts.bin').open('xb') as file:
            file.write(data)
        rows=[layers.Packet(*f) for f in layers.ROW.iter_unpack((Path(folder)/'layer-route.bin').read_bytes())]
        route['pause']=report(data,rows,pid,thread)
        return route
