"""Exercise a complete cross-process wrap, a final tail and a stopped reader."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import uuid
from operation_trace import Work,EVENT,LIMIT,demand
from stage_operations import BUILD,freeze,sha,preflight

BINARY=BUILD.parent/'pipe-32.exe'
RECEIPT=BINARY.with_suffix('.check.json')


def expected(frames,tail=True):
    h=hashlib.sha256()
    block=bytearray(1024*EVENT.size)
    for i in range(1,frames+1):
        start=(i-1)*1024
        for j in range(1,1024):
            EVENT.pack_into(block,(j-1)*EVENT.size,start+j,i,14,j,i,0,0,0,0,0,0)
        EVENT.pack_into(block,1023*EVENT.size,start+1024,i,26,i,0,0,0,0,0,0,0)
        h.update(block)
    if tail:
        h.update(EVENT.pack(frames*1024+1,frames+1,16,7,0,0,0,0,0,0,0))
    return h.hexdigest()


def run(mode,folder):
    channel='Local\\SFCLayer_'+uuid.uuid4().hex
    pipe=Work(channel)
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')}
        env['SFC_PAIR_LAYER_BUS']=channel
        if mode=='overflow':
            pipe.stop()
        with subprocess.Popen([str(BINARY),mode],cwd=folder,env=env,
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW) as app:
            try:
                result=app.communicate(timeout=50)[0]
            except subprocess.TimeoutExpired:
                app.kill()
                app.wait(timeout=5)
                raise
            demand(not app.returncode,'Invalid pipe reply '+repr(result))
            thread,hz,closed,lost=map(int,result.split())
            details=pipe.save(folder,app.pid,dict(pid=app.pid,thread=thread,hz=hz))
        demand(lost==details['discarded'] and details['closed']==closed*EVENT.size and
               not details['other'] and 0<details['peak_pending']<=LIMIT,'Pipe counter disagreement')
        if mode=='wrap':
            demand(closed==4096*1024 and not lost and details['bytes']==(closed+1)*EVENT.size and
                   details['sha256']==expected(4096),'Lost, reused or reordered data')
        else:
            demand(closed==LIMIT and lost==1024 and details['bytes']==LIMIT*EVENT.size and
                   details['sha256']==expected_prefix(),'Unread evidence overwritten')
        return {k:details[k] for k in ('closed','bytes','discarded','compressed','peak_pending','sha256')}
    finally:
        pipe.close()


def expected_prefix():
    return expected(LIMIT//1024,tail=False)


def prove():
    preflight(80*1024**2)
    record={'binary':sha(BINARY),'version':Work.version}
    for mode in ('wrap','overflow'):
        with tempfile.TemporaryDirectory(dir=BUILD.parent,prefix='pipe-') as folder:
            record[mode]=run(mode,Path(folder))
    demand(sha(BINARY)==record['binary'],'Producer changed')
    return record


if __name__=='__main__':
    record=prove()
    freeze(RECEIPT,record)
    print(json.dumps(record))
