"""The graphics producer does not wait for a reader or overwrite unread events."""
import hashlib
from pathlib import Path
import sys
import unittest
import zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import operation_trace as w


class Pipe(unittest.TestCase):
    def test_wrap_and_unpublished_shutdown_tail(self):
        store=bytearray(w.EVENT.size*7)
        def get(index,count):
            return store[index*w.EVENT.size:(index+count)*w.EVENT.size]
        sink=w.Drain(get,7)
        raw=b''
        for i in range(24):
            e=w.EVENT.pack(i+1,1,1,*([i]*8))
            first=i%7*w.EVENT.size
            store[first:first+w.EVENT.size]=e
            raw+=e
            if i%6==5 and i<23:
                self.assertEqual(i+1,sink.take(i+1))
                self.assertEqual(i+1,sink.take(i+1))
        self.assertEqual(18,sink.copied)
        sink.take(24)
        packed=sink.finish()
        self.assertEqual(raw,zlib.decompress(packed))
        self.assertEqual(hashlib.sha256(raw).hexdigest(),sink.digest.hexdigest())
        self.assertEqual(6,sink.peak)
        with self.assertRaises(ValueError):
            sink.take(24)

    def test_bad_counters_and_truncation_never_publish(self):
        sink=w.Drain(lambda i,n:b'\0'*w.EVENT.size*n,4)
        for invalid in (5,-1,1.1,False):
            with self.assertRaises(ValueError):
                sink.take(invalid)
        self.assertEqual(0,sink.copied)
        sink.take(4)
        for invalid in (3,9,w.MAX_EVENTS+1):
            with self.assertRaises(ValueError):
                sink.take(invalid)
        short=w.Drain(lambda i,n:b'a',4)
        with self.assertRaises(ValueError):
            short.take(3)
        self.assertEqual(0,short.copied)

    def test_packed_space_never_expands(self):
        sink=w.Drain(lambda i,n:b'\0'*w.EVENT.size*n,4,limit=4)
        with self.assertRaises(ValueError):
            sink.take(4)
            sink.finish()


if __name__=='__main__':
    unittest.main()
