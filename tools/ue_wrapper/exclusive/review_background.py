"""Cross-check the latest private failure series and the original focus trials."""
import argparse
import json
import re

from background_checks import ROOT as LAB,proof,CASES,SIZE,check
from background_window import work_folder
from stage_operations import sha,freeze,ROOT
from operation_trace import demand

FOCUS=('102202-951335-focus','102211-408183-focus-timeout','102218-698672-focus-cancel',
       '102225-017254-takeover','102232-323449-shutdown','102239-649340-gap',
       '102257-936534-gap-idle','102306-227012-gap-timeout','102326-563868-gap-cancel',
       '102336-873981-gap-close','102347-150214-gap-exit')


def session(row,mode,receipt,timing):
    final=row['final']
    expected={'first-gap-idle':8,'first-gap-timeout':8,'first-gap-exit':9}.get(mode,0)
    demand(row['mode']==mode and row['receipt']==receipt and row['passed'] and
           row['host_exit']==row['native_exit']==0 and not final['inputError'] and
           final['stop'] and not final['held'] and final['error']==expected and
           timing==row['timing'] and timing['complete'] and
           timing['source']-timing['dropped']==timing['unique']==final['shown'],
           'Invalid historical session or changed counters')
    demand(row['focus_violations']==int(mode=='first-takeover'),'Unexpected focus violations')
    if mode in ('first-focus-timeout','first-focus-cancel'):
        demand(not final['inputEvents'] and not final['hostActive'] and row['shell_restored'],
               'Unexpected input during cancelled activation')
    if mode.startswith('first-gap') and mode!='first-gap-idle':
        demand(row['blocked_input'],'Forwarding during transition')
    if mode=='first-gap':
        demand(row['blocked_first'] and row['post_gap_click'] and final['inputReleases']==1,
               'Transition input release or fresh pair failed')
    return dict(mode=mode,source=timing['source'],shown=final['shown'],dropped=timing['dropped'],
                error=expected,releases=final['inputReleases'])


def original(receipt):
    rows=[]
    for name in FOCUS:
        stamp,us,tail=name.split('-',2)
        mode='first-'+tail
        folder=proof.OUT/'session'/f'20261231-{stamp}-{us}-{mode}'
        raw=folder/'image-timing.bin'
        record=folder/'session.json'
        row=json.loads(record.read_bytes())
        demand(row['supervisor_inputs'] and all((ROOT/k).resolve().is_relative_to(ROOT) and
               sha(ROOT/k)==v for k,v in row['supervisor_inputs'].items()),'Changed supervisor')
        hz=row['timing']['frequency']
        timing=dict(frequency=hz,**proof.summarize(raw.read_bytes(),dict(row['final'],native_only=False),hz))
        rows.append(dict(session(row,mode,receipt,timing),input_hash=sha(record),timing_hash=sha(raw)))
    return rows


def audit(report):
    demand(re.fullmatch(r'\d{8}-\d{6}-\d{6}-rgba-series\.json',report),'Invalid case series')
    series=json.loads((LAB/report).read_bytes())
    receipt=proof.verify_package()
    producer=sha(proof.PRODUCER)
    demand(not series['live'] and receipt==series['receipt'] and producer==series['producer']
           and [r['case'] for r in series['trials']]==list(CASES),'Changed receiver or missing scenario')
    folders=set()
    for result in series['trials']:
        folder=work_folder(LAB/'proof'/result['result'])
        demand(folder not in folders,'Repeated window')
        folders.add(folder)
        record=json.loads((folder/'confirmed.json').read_bytes())
        first=json.loads((folder/'raw.json').read_bytes())
        frames=check(folder,record)
        demand(first=={k:(False if k=='passed' else v) for k,v in record.items() if k!='captures'}
               and record['mode']==result['case'] and record['private_window'] and record['passed']
               and record['captures']==frames and record['producer']==producer and record['receipt']==receipt
               and record['extent']==list(SIZE) and result['exits']==record['exits']
               and result['shown']==record['state']['shown']==len(frames)
               and result['error']==record['state']['error'] and
               sum(i['pixels'] for i in frames)==result['pixels'],'Disagreement on packaged window')
    return dict(current=series,earlier_focus=original(receipt),gameplay=False,suppression_allowed=False)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('series')
    name=p.parse_args().series
    data=audit(name)
    dest=LAB/(name[:-5]+'-review.json')
    if not dest.exists():
        freeze(dest,data)
    demand(json.loads(dest.read_bytes())==data,'Different offline recovery evidence')
    print(len(data['current']['trials']),'new receiver cases and',len(data['earlier_focus']),
          'earlier foreground cases verified')
