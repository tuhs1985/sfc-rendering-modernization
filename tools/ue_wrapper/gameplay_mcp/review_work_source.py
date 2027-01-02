"""Print a candidate catalog entry after the primary review. Offline developer CLI only."""
import argparse
import json
from pathlib import Path
import re
import sys

if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gameplay_mcp import catalog, work


def _recheck(folder):
    # Only the development terminal imports the authoritative reviewer. The MCP process
    # cannot invoke the reviewer, supply a path, select a run by date or enroll a source.
    import review_work
    report = review_work.proof.LAB/'reviews'/(folder.name+'.json')
    if not report.is_file() or report.resolve()!=report:
        raise ValueError('Run exclusive/review_work.py on this closed trial first.')
    expected = json.loads(report.read_bytes())
    if (expected['run']!=folder.name or expected['suppression_allowed'] is not False
            or json.loads(json.dumps(review_work.review(folder)))!=expected):
        raise ValueError('Primary review differs from the saved evidence.')


def _audit_retirement(folder,files):
    """Independent offline evidence only. Never issue a graphics qualification receipt."""
    import review_work as native
    from gameplay_mcp.primary import Snapshot, storage, dv
    from gameplay_mcp.recording import timing, require
    from hashlib import sha256

    def load(name):
        return json.loads(files[name+'.json'])

    manifest,result,summary = load('manifest'),load('result'),load('outer-scenes')
    route,trace = load('layer-route'),load('graphics-ops')
    control = manifest['layer_observer']
    proof = native.proof
    require(proof.identity(proof.record(control['receipt']))==control)
    scene = control['scene']
    require(re.fullmatch('[a-f0-9]{64}',scene['receipt']))
    stored = json.loads((proof.scene.LAB/'receipts'/(scene['receipt']+'.json')).read_bytes())
    require(proof.scene.key(stored)==scene['receipt'] and scene==dict(receipt=scene['receipt'],
            **{k:v for k,v in stored['inputs'].items() if k!='files'}))
    require(native.outcome(summary)==result['outer_status'] and load('fleet-storage')['version']==65
            and route==result['layer_route'] and trace==result['work_trace']
            and native.complete(trace,route,result['target_pid']))
    display = native.delivery.review(folder,work.PROBE,work.TRIAL)
    native.bind(manifest,result,summary,native.outer.review(folder))
    for name in ('layer-route.bin','image-timing.bin'):
        require(sha256(files[name]).hexdigest()==display['hashes'][name])
    snapshot = Snapshot(files)
    scenes = storage.load(snapshot,'outer-scenes')
    owners = storage.load(snapshot,'owner-draws')
    data,rows,graphics = work.open_trace(files,route,trace,retired_buffers=True)
    stamps = [row[0] for row in timing.ROW.iter_unpack(files['image-timing.bin'])]
    source = native.account(rows,stamps,dv.journal(scenes,owners),summary['hz'])
    links = native.work_join.correlate(rows,dv.journal(scenes,owners))
    joined = native.work_join.join(rows,data,links)
    require(source['intervals']['primary']==display['linked_scenes']
            and source['source']['primary']==summary['draws']['primaries']
            and source['source'].get('alternate',0)+source['source'].get('additional',0)==summary['models']['calls']
            and joined['ranges']==graphics['draw_ranges']==source['observed']['draws']
            and joined['conversions']==graphics['routes'] and not graphics['unsupported']
            and joined['frames']==graphics['frames']==route['records'])
    return dict(run=folder.name,primary=source['intervals']['primary'],positions=source['source']['primary'],
                events=graphics['events'],intervals=graphics['frames'],ranges=joined['ranges'],
                conversions=joined['conversions'],route_failures=graphics['route_failures'],
                strict_review_passed=False,suppression_allowed=False,
                tail=graphics['after_present'],retirement=graphics['retirement'])


def candidate(name, *, retired_buffers=False):
    if not re.fullmatch('[0-9]{8}-[0-9]{6}-[0-9]{6}-in-game',name):
        raise ValueError('Expected an exact closed run ID.')
    run = catalog.Run(name,'WORK','')
    files = catalog._inputs(run)
    result = json.loads(files['result.json'])
    if result['normal_game_exit'] is not True or result['final_report_complete'] is not True:
        raise ValueError('Trial is still open or incomplete.')
    work.verify_trial(json.loads(files['manifest.json']),result,result['layer_route'],files)
    digest = catalog.signature(files)
    if retired_buffers:
        audit = _audit_retirement(catalog.RUNS/name,files)
    else:
        _recheck(catalog.RUNS/name)
    del files
    if catalog.signature(catalog._inputs(run))!=digest:
        raise ValueError('Recording changed during review.')
    if retired_buffers:
        print(json.dumps(audit))
    return catalog.Run(name,'WORK',digest,retired_buffers=retired_buffers)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run',help='Exact closed native WORK trial ID')
    cli.add_argument('--audit-retirement',action='store_true',
                     help='Independently audit closed buffers for replay only. No graphics approval.')
    args = cli.parse_args()
    try:
        print(candidate(args.run,retired_buffers=args.audit_retirement))
    except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
        cli.error(str(exc))
