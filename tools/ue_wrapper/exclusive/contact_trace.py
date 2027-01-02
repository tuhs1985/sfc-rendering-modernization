"""Private OP journal. Read only after confirmed exit. No game addresses or pixels."""
from collections import Counter
import hashlib
import json
import re
import struct
import zlib

import observation as scene
import source_delta as delta
from operation_trace import demand
from source_records import ROW
from stage_source_load import OFFSET, LIMIT, MAX, PACKED

HEADER=struct.Struct('<6IQ40s5I')
RESERVE=PACKED+65536
NAMES=('reserved open closed placed listed pass selected immediate primitive accepted device result '
       'image texture applied content gate surface writer glyph cursor invalid geometry copy state retire glyph_miss '
       'world_start world_letter world_draw world_point world_cue').split()
GLYPH_MISSES=('reserved','no_data','no_extent','no_lock','pitch','destination','ambiguous')
LEGACY_PROBE='EXCLUSIVE-CONTACT-001'
PROBE='EXCLUSIVE-CONTACT-002'
WORLD_PROBE='EXCLUSIVE-CONTACT-003'
EFFECTS_PROBE='EXCLUSIVE-CONTACT-004'
TRIAL='B-passive-contact'


def expand(packed,meta):
    size=meta['bytes']
    demand(type(size) is int and 0<size<=MAX and not size%ROW.size and
           0<len(packed)==meta['compressed']<=PACKED,'Invalid contact archive extent')
    archive=zlib.decompressobj()
    try:
        raw=archive.decompress(packed,size+1)
    except zlib.error as exc:
        raise ValueError('Corrupt contact recording') from exc
    demand(archive.eof and not archive.unused_data and not archive.unconsumed_tail and
           len(raw)==size and hashlib.sha256(raw).hexdigest()==meta['sha256'],'Changed contact recording')
    return raw


class Contact(scene.Channel):
    version=73
    size=OFFSET+MAX
    name_pattern=re.compile(r'Local\\SFCContact_[a-f0-9]{32}\Z')

    def __init__(self,outer):
        demand(scene.Observation.name_pattern.fullmatch(outer),'Expected scene token')
        super().__init__('Local\\SFCContact_'+outer[-32:],create=True)

    def snapshot(self,pid,outer):
        demand(not self.validate(),'Changed contact header')
        original=self.read(32,HEADER.size)
        producer,thread,n,lost,other,closed,hz,tail,count,pre,unknown,depth,skipped=HEADER.unpack(original)
        demand(pid==producer==outer['pid']>0 and thread==outer['thread']>0 and hz==outer['hz']>0,
               'Unbound OP contact')
        demand(0<=n<LIMIT and 0<count<=delta.MAX_ROWS and closed==1 and not lost,
               f'Incomplete OP contact. blocks={n} events={count} lost={lost} closed={closed}')
        raw=self.read(OFFSET,n*ROW.size)+tail
        demand(self.read(32,HEADER.size)==original,'Contact is still changing')
        packed=zlib.compress(raw,level=3)
        meta=dict(version=self.version,pid=pid,thread=thread,hz=hz,bytes=len(raw),
                  compressed=len(packed),sha256=hashlib.sha256(raw).hexdigest(),
                  events=count,other_thread=other,prelude=pre,unresolved=unknown,
                  outstanding=depth,untracked=skipped,lost=lost,closed=closed,
                  suppression_allowed=False)
        demand(expand(packed,meta)==raw,'Contact round trip failed')
        return packed,meta

    def save(self,folder,pid,outer):
        packed,meta=self.snapshot(pid,outer)
        with (folder/'source-ops.z').open('xb') as file:
            file.write(packed)
        with (folder/'source-ops.json').open('x',encoding='utf8') as file:
            json.dump(meta,file,indent=2)
        return meta


class WorldContact(Contact):
    """Opt-in tactical commands. The default and --text use version 73."""
    version=74


class EffectsContact(Contact):
    """Only the explicit --effects option selects this wider sample."""
    version=75


def decode(packed,meta):
    demand(meta['version'] in (72,Contact.version,WorldContact.version,EffectsContact.version) and meta['closed']==1 and not meta['lost'] and
           meta['suppression_allowed'] is False,'Not a sealed OP diagnostic')
    raw=delta.decode(expand(packed,meta))
    demand(0<meta['events']<=delta.MAX_ROWS and len(raw)==meta['events']*ROW.size,'Contact count mismatch')
    return raw


def records(packed,meta):
    return ROW.iter_unpack(decode(packed,meta))
