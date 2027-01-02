"""The scope close is earlier than the game-surface edit."""
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/ue_wrapper/exclusive'))
import world_delivery as d


class Delivery(unittest.TestCase):
    def packet(self):
        f=NS(seq=13,start=2**32-8,finish=2**32-2,last=2**32-5,draw=2**32-4)
        s=NS(tick=f.draw)
        p=NS(ordinal=88,resolve=2**32+3,read=2**32+12,write=2**32+20,
             unpack=2**32+21,end=2**32+22)
        gates={45:0,55:2,56:18,53:23}
        return [f,s,p,gates,2**32+19]

    def test_consecutive_clock_words_across_rollover(self):
        v=d.timeline(*self.packet())
        self.assertEqual(v['close_to_read'],14)
        self.assertEqual(v['read_to_leave'],6)
        self.assertEqual(v['guard_to_read'],10)
        self.assertEqual(v['last_model_to_close'],2)

    def test_reject_wrong_schedule_or_neighbor(self):
        for edit in ('read','write','resolve','end'):
            p=self.packet()
            setattr(p[2],edit,p[2].end+30)
            with self.assertRaises(ValueError):
                d.timeline(*p)
        p=self.packet()
        p[3][55]=0xfffffffd
        with self.assertRaises(ValueError):
            d.timeline(*p)
        p=self.packet()
        p[1].tick=p[0].finish+1
        with self.assertRaises(ValueError):
            d.timeline(*p)
