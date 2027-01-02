"""Passive-only synthetic host isolation. Never use this to test player input."""
from ctypes import wintypes as W
import ctypes as C
import os
from pathlib import Path
import subprocess
import sys
import uuid

import observation
import proof
from stage_operations import BUILD
from operation_trace import demand

ROOT=BUILD.parent/'background'


class Startup(C.Structure):
    _fields_=[('size',W.DWORD),('reserved',W.LPWSTR),('desktop',W.LPWSTR),('title',W.LPWSTR),
              ('values',W.DWORD*7),('flags',W.DWORD),('show',W.WORD),
              ('bytes',W.WORD),('data',C.c_void_p),('handles',W.HANDLE*3)]


class Info(C.Structure):
    _fields_=[('process',W.HANDLE),('thread',W.HANDLE),('pid',W.DWORD),('tid',W.DWORD)]


def api(module,name,result,*args):
    fn=getattr(module,name)
    fn.argtypes=list(args)
    fn.restype=result
    return fn


def checked(ok):
    if not ok:
        raise C.WinError(C.get_last_error())
    return ok


def work_folder(folder):
    folder=Path(folder)
    demand(folder.is_dir() and folder.resolve()==folder and
           folder.parent==ROOT/'proof' and folder.name and
           folder.name.split('-')[-1] in proof.EXPECTED,'Unexpected synthetic window location')
    return folder


class Background:
    """Use only an unselected, process-specific desktop for the pinned UE fixture.

    There is no switch, enumeration of existing windows, focus request, keyboard,
    mouse, hook, game command or modification of a player's desktop here.
    """
    def __init__(self):
        demand(sys.platform=='win32' and C.sizeof(Startup)==104 and C.sizeof(Info)==24,
               'Use the x64 Windows test host')
        user=C.WinDLL('user32',use_last_error=True)
        self.kernel=C.WinDLL('kernel32',use_last_error=True)
        create=api(user,'CreateDesktopW',W.HANDLE,W.LPCWSTR,W.LPCWSTR,C.c_void_p,
                   W.DWORD,W.DWORD,C.c_void_p)
        self.end=api(user,'CloseDesktop',W.BOOL,W.HANDLE)
        self.close_handle=api(self.kernel,'CloseHandle',W.BOOL,W.HANDLE)
        self.name='SFCProof_'+uuid.uuid4().hex
        # Create window and read/write objects only. No switch permission.
        self.handle=checked(create(self.name,None,None,0,0x83,None))
        self.children=[]

    def __enter__(self):
        return self

    def __exit__(self,*args):
        try:
            for app in self.children:
                if app.poll() is None:
                    app.terminate()
                    app.wait(5)
                checked(self.close_handle(app.info.process))
        finally:
            checked(self.end(self.handle))

    def start(self,folder,link,width,height):
        demand(proof.Bus.name_pattern.fullmatch(link) and
               (width,height) in ((640,360),(1920,1080)),'Unqualified fixture or extent')
        folder=work_folder(folder)
        args=proof.host_args(folder,width,height)
        demand(Path(args[0]).resolve()==proof.HOST and proof.HOST.is_relative_to(proof.PACKAGE)
               and '-windowed' in args and '-unattended' in args and '-nosound' in args,
               'Unexpected synthetic host')
        env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
        env.update(SFC_PAIR_LINK=link,SFC_PAIR_CAPTURE=str(folder))
        block=C.create_unicode_buffer('\0'.join(k+'='+env[k] for k in sorted(env,key=str.upper))+'\0')
        start=api(self.kernel,'CreateProcessW',W.BOOL,W.LPCWSTR,W.LPWSTR,C.c_void_p,C.c_void_p,
                  W.BOOL,W.DWORD,C.c_void_p,W.LPCWSTR,C.POINTER(Startup),C.POINTER(Info))
        info=Info()
        cfg=Startup(size=C.sizeof(Startup),desktop=self.name,flags=1,show=0)
        # lpDesktop binds this test window before process start. The package
        # needs a real back buffer even when no person sees the window.
        checked(start(args[0],C.create_unicode_buffer(subprocess.list2cmdline(args)),None,None,False,
                      subprocess.CREATE_NO_WINDOW|0x400,block,str(folder),C.byref(cfg),C.byref(info)))
        app=Window(self.kernel,info)
        self.children.append(app)
        checked(self.close_handle(info.thread))
        return app


class Window:
    def __init__(self,kernel,info):
        self.info=info
        self.pid=info.pid
        self.signal=api(kernel,'WaitForSingleObject',W.DWORD,W.HANDLE,W.DWORD)
        self.status=api(kernel,'GetExitCodeProcess',W.BOOL,W.HANDLE,C.POINTER(W.DWORD))
        self.stop=api(kernel,'TerminateProcess',W.BOOL,W.HANDLE,W.UINT)

    def poll(self):
        status=self.signal(self.info.process,0)
        if status==258:
            return None
        value=W.DWORD()
        checked(status==0 and self.status(self.info.process,C.byref(value)))
        return value.value

    def wait(self,timeout):
        if self.signal(self.info.process,int(timeout*1000))==258:
            raise subprocess.TimeoutExpired('UE synthetic host',timeout)
        return self.poll()

    def terminate(self):
        if self.poll() is None:
            checked(self.stop(self.info.process,1))
