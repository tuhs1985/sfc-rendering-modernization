"""Bounded Windows observer for the bridge simulator. Run as a separate child."""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import re
import sys
import time

from performance_monitor import Windows


def by_process(entries, pids):
    engines={pid:{} for pid in pids}
    for name,value in entries:
        m=re.fullmatch(r'pid_(\d+)_(luid_.+_phys_\d+_eng_\d+_engtype_.+)',name.lower())
        if m and int(m[1]) in engines:
            counters=engines[int(m[1])]
            if m[2] in counters:
                raise ValueError('Duplicate engine instance')
            counters[m[2]]=value
    return engines


class Raw(C.Structure):
    _fields_=[('status',W.DWORD),('time',W.FILETIME),('first',C.c_int64),
              ('second',C.c_int64),('multi',W.DWORD)]


class Item(C.Structure):
    _fields_=[('name',W.LPWSTR),('raw',Raw)]


class Engines:
    """Read per-engine cumulative time, retaining only the trial processes."""
    def __init__(self):
        self.dll=C.WinDLL('pdh')
        self.query=W.HANDLE()
        self.counter=W.HANDLE()
        base=C.c_int64()
        self.check(self.dll.PdhOpenQueryW(None,0,C.byref(self.query)))
        try:
            self.check(self.dll.PdhAddEnglishCounterW(self.query,r'\GPU Engine(*)\Running Time',
                                                      0,C.byref(self.counter)))
            self.check(self.dll.PdhCollectQueryData(self.query))
            self.check(self.dll.PdhGetCounterTimeBase(self.counter,C.byref(base)))
            if base.value!=10_000_000:
                raise ValueError('Unsupported GPU counter timebase')
        except Exception:
            self.close()
            raise

    @staticmethod
    def check(code):
        if code:
            raise OSError(f'GPU counter status 0x{code&0xffffffff:08x}')

    def read(self,pids):
        self.check(self.dll.PdhCollectQueryData(self.query))
        size,count=W.DWORD(),W.DWORD()
        storage=None
        for _ in range(3):
            status=self.dll.PdhGetRawCounterArrayW(self.counter,C.byref(size),C.byref(count),storage)
            if status & 0xffffffff == 0x800007D2:  # PDH_MORE_DATA
                if size.value>8*1024*1024:
                    raise ValueError('Oversize GPU engine sample')
                storage=C.create_string_buffer(size.value)
                continue
            self.check(status)
            if not storage or count.value*C.sizeof(Item)>C.sizeof(storage):
                raise ValueError('Invalid GPU engine data')
            items=(Item*count.value).from_buffer(storage)
            return by_process(((item.name,item.raw.first) for item in items
                               if item.raw.status in (0,1) and item.name),pids)
        raise ValueError('Unstable GPU engine list')

    def close(self):
        self.dll.PdhCloseQuery(self.query)


class Process(C.Structure):
    _fields_=[('size',W.DWORD),('usage',W.DWORD),('pid',W.DWORD),('heap',C.c_size_t),
              ('module',W.DWORD),('threads',W.DWORD),('parent',W.DWORD),('priority',W.LONG),
              ('flags',W.DWORD),('name',W.WCHAR*260)]


class Thread(C.Structure):
    _fields_=[('size',W.DWORD),('usage',W.DWORD),('tid',W.DWORD),('pid',W.DWORD),
              ('priority',W.LONG),('delta',W.LONG),('flags',W.DWORD)]


class Processes:
    def __init__(self,k):
        k.CreateToolhelp32Snapshot.restype=W.HANDLE
        k.OpenThread.restype=W.HANDLE
        k.GetProcessIdOfThread.argtypes=[W.HANDLE]
        k.GetThreadTimes.argtypes=[W.HANDLE]+[C.POINTER(C.c_uint64)]*4
        k.GetThreadDescription.argtypes=[W.HANDLE,C.POINTER(W.LPWSTR)]
        k.LocalFree.argtypes=[W.HANDLE]
        self.k=k
        self.names={}
        self.tids={}

    def snapshot(self,processes):
        k=self.k
        snap=k.CreateToolhelp32Snapshot(2 if processes else 4,0)
        if snap==W.HANDLE(-1).value:
            raise C.WinError()
        with_handle=W.HANDLE(snap)
        try:
            entry=Process() if processes else Thread()
            entry.size=C.sizeof(entry)
            call=k.Process32FirstW if processes else k.Thread32First
            while call(with_handle,C.byref(entry)):
                yield entry
                call=k.Process32NextW if processes else k.Thread32Next
        finally:
            k.CloseHandle(snap)

    def receiver(self,ue):
        ids=[p.pid for p in self.snapshot(True)
             if p.parent==ue and p.name.lower()=='ue_output_receiver.exe']
        if len(ids)>1:
            raise ValueError('Ambiguous receiver')
        return ids[0] if ids else None

    def discover(self,pids):
        # Toolhelp walks every thread in the machine. Run once during warmup
        # and retain only this trial's identities. Process totals cover any
        # short-lived or later threads too.
        self.tids={t.tid:t.pid for t in self.snapshot(False) if t.pid in pids}

    def thread_times(self,pids):
        k=self.k
        result={pid:{} for pid in pids}
        for tid,pid in self.tids.items():
            if pid not in result:
                continue
            h=k.OpenThread(0x0800,False,tid)  # query limited information
            if not h:continue
            try:
                if k.GetProcessIdOfThread(h)!=pid:continue
                created,exit_,kernel,user=(C.c_uint64() for _ in range(4))
                if not k.GetThreadTimes(h,C.byref(created),C.byref(exit_),C.byref(kernel),C.byref(user)):
                    continue
                key=(tid,created.value)
                if key not in self.names:
                    text=W.LPWSTR()
                    name=''
                    if k.GetThreadDescription(h,C.byref(text))==0 and text:
                        name=text.value[:48]
                        k.LocalFree(text)
                    self.names[key]=f'{name}#{tid}@{created.value}'
                if user.value+kernel.value:
                    result[pid][self.names[key]]=user.value+kernel.value
            finally:
                k.CloseHandle(h)
        return result


class Cycles:
    """Use the trial's UE handle and pin its earliest observed active thread."""
    def __init__(self,win,threads,path):
        self.k=k=win.k
        pid,self.process=win.handles['ue']
        key=min(threads,key=lambda name:int(name.rsplit('@',1)[1]))
        tid,stamp=map(int,key.rsplit('#',1)[1].split('@'))
        self.thread=k.OpenThread(0x0800,False,tid)
        if not self.thread:raise C.WinError()
        try:
            created,exit_,kernel,user=(C.c_uint64() for _ in range(4))
            if (k.GetProcessIdOfThread(self.thread)!=pid
                    or not k.GetThreadTimes(self.thread,C.byref(created),C.byref(exit_),C.byref(kernel),C.byref(user))
                    or created.value!=stamp):
                raise ValueError('Changed UE thread identity')
            k.QueryProcessCycleTime.argtypes=k.QueryThreadCycleTime.argtypes=[W.HANDLE,C.POINTER(C.c_uint64)]
            self.out=(path.parent/'cycles.csv').open('x',buffering=65536)
            self.out.write(f'{pid},{tid},{stamp}\n')
            self.count=0
        except BaseException:
            k.CloseHandle(self.thread)
            raise

    def sample(self,clock):
        if self.count>=70000:return
        a,b=C.c_uint64(),C.c_uint64()
        start=clock()
        if not (self.k.QueryThreadCycleTime(self.thread,C.byref(a))
                and self.k.QueryProcessCycleTime(self.process,C.byref(b))):
            raise C.WinError()
        self.out.write(f'{start},{clock()},{b.value},{a.value}\n')
        self.count+=1

    def close(self):
        self.k.CloseHandle(self.thread)
        self.out.close()


def observe(path,coordinator,native,ue,watch=0):
    win=Windows(coordinator)
    pdh=cycles=None
    try:
        processes=Processes(win.k)
        pdh=Engines()
        targets=dict(coordinator=coordinator,native=native,ue=ue,observer=os.getpid())
        def clock():
            v=C.c_int64()
            win.k.QueryPerformanceCounter(C.byref(v))
            return v.value
        until=time.monotonic()+66
        with path.open('xb') as out:
            while win.alive() and time.monotonic()<until:
                start=time.monotonic()
                if 'receiver' not in targets:
                    child=processes.receiver(ue)
                    if child:targets['receiver']=child
                if not processes.tids and 'receiver' in targets and (path.parent/'native'/'warm').exists():
                    processes.discover(targets.values())
                begin=clock()
                engines=pdh.read(targets.values())
                threads=processes.thread_times(targets.values())
                counters={}
                for role,pid in targets.items():
                    proc=win.process(role,pid)
                    if 'error' in proc:raise OSError(proc['error'])
                    if proc.get('exited'):return
                    counters[role]=dict(pid=pid,created=proc['creation_ticks'],
                        cpu=round(win.previous[role][1]*1e7),engines=engines[pid],threads=threads[pid])
                host=win.sample({})
                end=clock()
                row=dict(begin=begin,end=end,counters=counters,devices=host['gpus'],system=host['system'])
                out.write((json.dumps(row,separators=(',',':'))+'\n').encode())
                out.flush()
                if out.tell()>8*1024**2:raise ValueError('Simulator sample budget exceeded')
                if watch and not cycles and threads.get(ue):
                    cycles=Cycles(win,threads[ue],path)
                if cycles:
                    while time.monotonic()<start+.1:
                        cycles.sample(clock)
                        time.sleep(.001)
                else:
                    time.sleep(max(0,.1-(time.monotonic()-start)))
    finally:
        if cycles:cycles.close()
        if pdh:pdh.close()
        win.close()


if __name__=='__main__':
    observe(Path(sys.argv[1]),*map(int,sys.argv[2:]))
