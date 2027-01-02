"""Specificity checks for a closed WORK recording. No input or draw authority.

A terminal six-index submission can be a useful lead. The B-ink replay has
pixels and blend-state evidence. WORK has neither. Never import a texture ID,
command position, pose or display ordinal from one recording into the other.
"""
from collections import Counter
import json

from draw_visibility import PRIMARY

from operation_trace import demand


def signature(draws):
    return tuple((e.op,e.d,e.e,e.f) for e in draws)


class TerminalStudy:
    def __init__(self):
        self.stats=Counter()
        self.rows=[]
        self.previous=None
        self.display=0
        self.current=None

    def observe(self,main,entry,outputs):
        frame,_,views,calls,_,_=entry
        last=main[-1]
        state=(views['draw'],tuple((e.owner,e.revision,e.pose) for e in calls if e.kind==PRIMARY))
        matches=sum(e.op==2 and e.f==6 for e in main)
        self.stats['six_indices']+=matches
        self.stats['model_intervals']+=1
        if self.current and (last.op!=2 or last.f!=6 or last.d!=self.current['resource']
                             or self.current['end']+1!=last.frame):
            self.current['same_next_suffix']=self.display+1==last.frame and self.tail==signature(main[-4:])
            self.current=None
        if last.op==2 and last.f==6:
            self.stats['six_last']+=1
            if not self.current:
                self.current=dict(start=last.frame,end=last.frame,resource=last.d,
                    prepared_viewport=outputs.get(last.d,{}).get('viewport'),
                    primary=frame.primary,source_frame=frame.frame,unchanged_steps=0,
                    same_prior_suffix=self.display+1==last.frame and self.previous==signature(main[-5:-1]),
                    same_next_suffix=None,first_view=views['draw'][-6:-2] if views['draw'] else None)
                self.rows.append(self.current)
            else:
                self.current['unchanged_steps']+=int(bool(state[0] and state[1]) and state==self.state)
            self.current['end']=last.frame
            self.state=state
            self.tail=signature(main[-5:-1])
        self.previous=signature(main[-4:])
        self.display=last.frame

    def report(self):
        return dict(counts=self.stats,groups=self.rows,mark_verified=False,
                    suffix='Last four main (opcode, PS0, PS1, count) before the candidate versus adjacent intervals')


def compare_ink(folder):
    import review_ink
    module=review_ink.ink
    packet=module.pause.layers
    verified=review_ink.review(folder,segments=True)
    route=json.loads((folder/'layer-route.json').read_bytes())
    stream=[packet.Packet(*row) for row in packet.ROW.iter_unpack((folder/'layer-route.bin').read_bytes())]
    bases=review_ink.review_pause.check_counts((folder/'pause-counts.bin').read_bytes(),stream,route)
    observed=module.decode((folder/'ink-counts.bin').read_bytes(),bases)
    counts=Counter()
    for base,row in zip(bases,observed,strict=True):
        if not any(s['first_ordinal']<=row['ordinal']<=s['last_ordinal'] for s in verified['segments']):
            continue
        draws=base['draws']
        demand(row['state'] in ('no_candidate','exact') and draws,'Unknown sampled pause state')
        counts[row['state']]+=1
        counts['six_indices']+=sum(n==6 and bool(code&1) for n,code in draws)
        counts['pattern']+=draws.count(module.SIGNATURE)
        counts['six_last']+=int(draws[-1][0]==6 and bool(draws[-1][1]&1))
        counts['equal_samples']+=row['checked']-row['mismatch']
    groups=[g for s in verified['segments'] for g in s['mirror']['located_runs']]
    demand(counts['exact']==sum(g['samples'] for g in groups),'Unlocalized replay')
    return dict(run=folder.name,counts=counts,views=groups,scope='Earlier capture only')
