"""Bounded preparation only; workers never own live IPC or scene admission."""
from concurrent.futures import ThreadPoolExecutor,Future
from threading import Lock
import time

class PreparationPool:
    def __init__(self,workers):
        self.limit=workers
        self.executor=ThreadPoolExecutor(max_workers=workers,thread_name_prefix='sfc-prepare')
        self.pending={};self.closed=False;self.completed=0;self.total_seconds=0.;self.maximum_seconds=0.

    def submit(self,key,work):
        if self.closed or key in self.pending or len(self.pending)>=self.limit:return False
        def run():
            start=time.perf_counter();return work(),time.perf_counter()-start
        self.pending[key]=self.executor.submit(run)
        return True

    def ready(self):
        results=[]
        for key,future in list(self.pending.items()):
            if not future.done():continue
            del self.pending[key]
            value,seconds=future.result() # Never wait on an unfinished future.
            self.completed+=1;self.total_seconds+=seconds;self.maximum_seconds=max(self.maximum_seconds,seconds)
            results.append((key,value))
        return results

    def close(self):
        if self.closed:return
        self.closed=True
        self.executor.shutdown(wait=True,cancel_futures=True)
        self.pending.clear()

class ImageCache:
    """One reader per filename; no cache lock is held during file I/O."""
    def __init__(self):self.lock=Lock();self.jobs={}
    def get(self,key,load):
        with self.lock:
            own=key not in self.jobs
            if own:self.jobs[key]=Future()
            future=self.jobs[key]
        if own:
            try:future.set_result(load())
            except BaseException as error:
                future.set_exception(error)
                # Failed decodes can retain large pixel buffers in tracebacks.
                # Existing waiters share this failure; later revisions may retry.
                with self.lock:
                    if self.jobs.get(key) is future:del self.jobs[key]
        return future.result()
