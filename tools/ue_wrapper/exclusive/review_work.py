"""Review closed native graphics observations against both earlier witnesses."""
import json
import re
import sys
import hashlib

from observe_operations import OperationTrial,complete
import verify_operations as proof
from operation_trace import demand,read as read_work
from review_operations import account,dv,outer,delivery
from review_observation import bind,outcome
import work_join


def review(folder):
    def load(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    meta,result,summary=load('manifest'),load('result'),load('outer-scenes')
    route=load('layer-route')
    display=delivery.review(folder,OperationTrial.probe_id,OperationTrial.label)
    check=meta['layer_observer']
    saved=proof.record(check['receipt'])
    scene=check['scene']
    data=json.loads((proof.scene.LAB/'receipts'/(scene['receipt']+'.json')).read_bytes())
    demand(proof.identity(saved)==check and proof.scene.key(data)==scene['receipt'] and
           scene==dict(receipt=scene['receipt'],**{k:v for k,v in data['inputs'].items() if k!='files'})
           and scene==meta['passive_scene'] and scene['schema']==5 and meta['scene_missions']==1
           and result['outer_status']==outcome(summary)=='SCENE_REVIEW_REQUIRED',
           'Different qualification, scene source or trial state')
    actual=outer.review(folder)
    demand('draws' in actual and 'models' in actual and load('fleet-storage')['version']==65,
           'Missing model evidence')
    bind(meta,result,summary,actual)
    capture=load('graphics-ops')
    demand(capture==result['work_trace'] and complete(capture,route,result['target_pid']),
           'Missing or stale recorder')
    graphics=read_work(folder,route)
    data=(folder/'layer-route.bin').read_bytes()
    images=(folder/'image-timing.bin').read_bytes()
    for name,raw in [('layer-route.bin',data),('image-timing.bin',images)]:
        demand(hashlib.sha256(raw).hexdigest()==display['hashes'][name],'Different timing source')
    rows=[delivery.survey.Packet(*r) for r in delivery.survey.ROW.iter_unpack(data)]
    stamps=[s[0] for s in delivery.timing.ROW.iter_unpack(images)]
    def journal():
        return dv.journal(outer.storage.load(folder,'outer-scenes'),outer.storage.load(folder,'owner-draws'))
    work=account(rows,stamps,journal(),summary['hz'])
    joined=work_join.read(folder,work_join.correlate(rows,journal()))
    demand(work['intervals']['primary']==display['linked_scenes'] and
           work['source']['primary']==summary['draws']['primaries'] and
           joined['ranges']==graphics['draw_ranges'] and joined['conversions']==graphics['routes'] and
           joined['frames']==graphics['frames']==route['records'],'Incomplete ownership or graphics clocks')
    return dict(run=folder.name,source=work,display=display,graphics=graphics,joined=joined,
                work_trace=capture,suppression_allowed=False,
                missing=['Successful original submissions and their exact post-clip spans',
                         'Surface edit meaning and destination dependence',
                         'Independent native GPU execution and live recovery'])


if __name__=='__main__':
    demand(len(sys.argv)==2 and re.fullmatch(r'\d{8}-\d{6}-\d{6}-in-game',sys.argv[1]),
           'Usage: review_work.py <closed native run name>')
    run=sys.argv[1]
    result=review(proof.stage.RUNS/run)
    dest=proof.LAB/'reviews'/(run+'.json')
    if not dest.exists():
        proof.freeze(dest,result)
    demand(json.loads(dest.read_bytes())==json.loads(json.dumps(result)),'Review changed')
    print(dest)
    print(json.dumps({k:v for k,v in result['joined'].items() if not isinstance(v,dict)}))
