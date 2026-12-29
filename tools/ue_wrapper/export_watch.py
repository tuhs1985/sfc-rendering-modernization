"""Read-only diagnostic observer of UE export v4. Never opens or signals events."""
import csv
import ctypes as C
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

# Layout pinned by ue_export_channel.h and ue_output_contract.h.
def valid(base, producer, consumer, lo, hi, frequency):
    hdr = C.string_at(base,64)
    return (struct.unpack_from('<4I2QI',hdr) == (0x31584555,4,1280,producer,lo,hi,consumer)
            and struct.unpack_from('<Q',hdr,48)[0] == frequency)


def await_consumer(base, identity, frequency):
    # The receiver process exists before it claims the export channel.
    # Only its empty PID is transient. Never accept another consumer.
    producer,consumer,lo,hi=identity
    until=time.monotonic()+3
    while True:
        header=C.string_at(base,56)
        fields=struct.unpack_from('<4I2Q4IQ',header)
        names=('magic','version','size','producer','session_lo','session_hi',
               'consumer','stop','error','processed','frequency')
        expected=(0x31584555,4,1280,producer,lo,hi,consumer,0,0,fields[9],frequency)
        bad=[key for key,a,b in zip(names,fields,expected) if a!=b]
        if not bad:
            return
        if bad!=['consumer'] or fields[6]!=0:
            raise ValueError('Export header mismatch: '+', '.join(bad))
        if time.monotonic()>=until:
            raise TimeoutError('Export consumer never claimed the channel')
        time.sleep(.01)


def snapshot(base, slot, producer, consumer, lo, hi):
    start = base + 128 + 576*slot
    phase = C.c_uint32.from_address(start).value
    if phase not in (1,2,3,4):
        return None
    # Writing begins before packet assignment. Require two consistent copies
    # and join on exact frame, sequence, cohort and monotonic output later.
    data = C.string_at(start+8,184)
    if data != C.string_at(start+8,184) or phase != C.c_uint32.from_address(start).value:
        return None
    if (struct.unpack_from('<III',data)!=(0x31584555,4,320)
            or struct.unpack_from('<II',data,16)!=(producer,consumer)
            or struct.unpack_from('<QQ',data,56)!=(lo,hi)):
        return None
    frame,seq,_,cohort = struct.unpack_from('<4Q',data,120)
    return phase,frame,seq,cohort,struct.unpack_from('<Q',data,176)[0]


def bounds(events, identity, offered, received):
    """Observed ranges only. Absence of a short phase is inconclusive."""
    spans = {}
    for qpc,slot,phase,*key in events:
        if tuple(key)==identity and offered<=qpc<=received:
            spans.setdefault(phase,[qpc,qpc])[1]=qpc
    return spans


def locate(pid, folder=None):
    # Only inspect the receiver child of this checkout's renderer.
    script = ('$ErrorActionPreference="Stop";for($i=0;$i -lt 120;$i++){if(Test-Path -LiteralPath export.stop){break};'
              '$r=Get-CimInstance Win32_Process -Filter "ParentProcessId='+str(int(pid))+
              ' AND Name=\'ue_output_receiver.exe\'";if($r){'
              'Write-Output "$($r.ProcessId) $($r.CommandLine)";break};Start-Sleep -Milliseconds 500}')
    out = subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                                  cwd=folder,creationflags=subprocess.CREATE_NO_WINDOW,timeout=80)
    match = re.search(rb'^(\d+) .*?--stream "(Local\\SFCUEExport-\{[A-Fa-f0-9-]{36}\})" (\d+) (\d+) (\d+) ',out)
    if not match or int(match[3])!=pid or b'--game-pool' not in out:
        raise RuntimeError('No matching game export')
    return match[2].decode('ascii'),pid,int(match[1]),int(match[4]),int(match[5])


def observe(target, folder, seconds=330):
    name,*identity = target
    k = C.WinDLL('kernel32',use_last_error=True)
    k.OpenFileMappingW.restype = k.MapViewOfFile.restype = C.c_void_p
    handle = k.OpenFileMappingW(4,False,name)  # FILE_MAP_READ, never create
    if not handle:
        raise C.WinError(C.get_last_error())
    base = k.MapViewOfFile(C.c_void_p(handle),4,0,0,1280)
    k.CloseHandle(C.c_void_p(handle))
    if not base:
        raise C.WinError(C.get_last_error())
    try:
        freq,stamp = C.c_longlong(),C.c_longlong()
        k.QueryPerformanceFrequency(C.byref(freq))
        await_consumer(base,identity,freq.value)
        end = time.monotonic()+seconds
        count = 0
        last = [None,None]
        # One QPC timestamp per poll, including idle polls. Keep all samples
        # in memory until shutdown to avoid per-frame file writes (1.12 MB max).
        from array import array
        heartbeat = array('Q')
        stop = folder/'export.stop'
        with (folder/'export.csv').open('x',newline='',buffering=65536) as f:
            writer = csv.writer(f)
            while time.monotonic()<end and count<140000:
                if C.c_int32.from_address(base+36).value or (count%128==0 and stop.exists()):
                    break
                k.QueryPerformanceCounter(C.byref(stamp))
                heartbeat.append(stamp.value)
                for slot in range(2):
                    row = snapshot(base,slot,*identity)
                    # Keep endpoints of long phases and all changes.
                    if row:
                        if last[slot] and last[slot][2:]!=row:
                            writer.writerow(last[slot])
                        if not last[slot] or last[slot][2:]!=row:
                            writer.writerow((stamp.value,slot,*row))
                        last[slot]=(stamp.value,slot,*row)
                    elif last[slot]:
                        writer.writerow(last[slot])
                        last[slot]=None
                count+=1
                time.sleep(.002)
            for row in last:
                if row:
                    writer.writerow(row)
        with (folder/'export-qpc.bin').open('xb') as f:
            heartbeat.tofile(f)
    finally:
        k.UnmapViewOfFile(C.c_void_p(base))


if __name__=='__main__':
    directory = Path(sys.argv[2]).resolve()
    observe(locate(int(sys.argv[1]),directory),directory)
