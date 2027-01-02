"""Qualify an isolated observer. Read-only verification never runs the test binaries."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile

from observation import HERE,ROOT,Observation,analyze,fixture,rows,fixture_legacy,storage
from draw_visibility import journal,reconcile,model
from review_models import compare,ROW as MODEL_ROW
from stage_observation import (LAB,OUT,SOURCE,PARENT,DLL,IN_GAME,COMPONENT,FIXTURE,FLEET,
                               source,sha,inspect_pe,client_proof,preflight)
from pin_baseline import inventory,freeze
from observe_layers import b
from component_qualification import require_qualification
from evidence_storage import require_ue_space

POINTER=OUT/'proof.json'
CALLBACKS=dict(records=8,sequence_gaps=0,primary_frames=2,no_primary_after_ship=2,
               moving_without_primary=2,resized_without_primary=1,continuous_returns=1,
               view_confirmed_at_close=6,first_matches_draw=2,end_matches_draw=2,
               unclassified_wrappers=2,invalid=2,faults={'device':1})


MODEL_CHECKS=dict(calls=10,scenes=3,peak_per_scene=8,alternate=1,unnamed=6,unmatched=4,
                  other_view=7,missing_view=0,missing_pose=0,invalid_pose=0,named_same_view=3,
                  basenames={'dart.mod':3},routes={'manager_visual':4,'second_visual':1,
                                                  'unclassified':4,'alternate':1})


ORIGIN_CHECKS=dict(alternate=1,indexed=2,overlay=2,matched_pairs=2,children=2)


def callback_fixture(output=None,draws_output=None,extras=False,origins=False):
    channel=Observation()
    try:
        argv=[str(COMPONENT)]+(['--origins'] if origins else ['--models'] if extras else [])
        with subprocess.Popen(argv,env=dict(os.environ,SFC_SCENE_OBS=channel.name),
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as child:
            try:
                lines,_=child.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            if child.returncode:
                raise ValueError(f'Callback verification failed ({child.returncode}): {lines!r}')
            data,meta=channel.read_closed(child.pid)
            details=channel.read_draws(child.pid)
            samples=channel.read_models(child.pid)
        models=compare(data,details,samples)
        if origins:
            from verify_replay import fnv
            from review_models import ORIGIN
            fingerprint=fnv(struct.pack('<9f',-2,1,0,0,2,1,3,0,-1))
            records=[(r[3],ORIGIN.unpack_from(r[8])) for r in MODEL_ROW.iter_unpack(samples) if r[5]&64]
            expected=[(4,(3,1,0,0,0,0,fingerprint,0))]
            expected.extend((route,(3,3,1,1,1,2,fingerprint,epoch))
                            for epoch in (1,2) for route in (5,6))
            if (models['origins']!=ORIGIN_CHECKS or records!=expected or models['calls']!=14 or
                    models['unmatched']!=9 or any(meta[k] for k in ('dropped','abandoned','orphans'))):
                raise ValueError(f'Incorrect fragment parent, scope or model: {models}')
            return dict(models['origins'])
        expected=dict(CALLBACKS)
        reasons={'alternate_count':1}
        if extras:
            reasons['no_alternate']=8
            expected.update(unclassified_wrappers=10)
            checks=MODEL_CHECKS
            labels=[(t[3],t[5],model(t[7])[3]) for t in MODEL_ROW.iter_unpack(samples) if t[5]&4]
            if labels!=[(1,63,1.),(1,63,2.),(2,63,1.)]:
                raise ValueError('Unexpected model provenance, instance collapse or stale reuse')
        else:
            checks=dict(calls=2,alternate=1,unmatched=1,basenames={})
        if any(models[k]!=v for k,v in checks.items()):
            raise ValueError(f'Unexpected unowned samples: {models}')
        draws=reconcile(data,details,[],[])
        if (draws['primary_pose_valid']!=3 or draws['alternate_calls']!=1 or
                draws['unknown_calls']!=sum(reasons.values()) or draws['unresolved_reasons']!=reasons or
                draws['published']!=2 or draws['raw_not_drawn']!=1 or draws['unsampled_draws']!=2 or
                draws['after_seal_draws']!=1 or draws['missing_revision'] or draws['revision_mismatch'] or
                draws['pose_equal']!=2 or draws['scope_flags']!=({'130':1} if extras else {}) or
                draws['issues']!=(2 if extras else 1)):
            raise ValueError(f'Incorrect native draw evidence: {draws}')
        values=[(f.frame,x.owner,model(x.pose)[3]) for f,_,_,calls,_,_ in journal(data,details)
                for x in calls if x.kind==1]
        if values!=[(4,1,300.),(4,2,-300.),(7,1,300.)]:
            raise ValueError('Wrong location during first or returning ship draw')
        result=analyze(data,[],[])
        if any(meta[k] for k in ('dropped','abandoned','orphans')) or any(
                result[k]!=v for k,v in expected.items()):
            raise ValueError(f'Wrong source transition: {result} {meta}')
        items=list(rows(data))
        if ([f.frame for f,_,_ in items]!=list(range(8)) or
                [ids for _,ids,_ in items]!=[{}, {}, {}, {}, {1:15,2:15}, {1:1}, {1:1}, {1:15}] or
                [cams['end'][3] for _,_,cams in items]!=list(range(8)) or
                [cams['end'][34] for _,_,cams in items]!=[1720]*6+[1920]*2):
            raise ValueError('Original clock, owner stages, projection or viewport changed')
        if output is not None:
            output.write_bytes(fixture_legacy(data))
        if draws_output is not None:
            draws_output.write_bytes(details)
        return MODEL_CHECKS if extras else CALLBACKS
    finally:
        channel.close()


FLEET_CHECKS=dict(scenes=11226,primaries=494000,duplicate_primary=7600,events=1022049,
                  capture_failed=7600,capture_slot_used=7600,staged_only=7600,
                  missing_revision=15200,pose_equal=478800,primary_pose_valid=494000,
                  unknown_calls=45623,issues=7600)


def fleet_fixture():
    """Exercise multiple x86 windows and the post-exit writer, parser and joins."""
    channel=Observation()
    try:
        with subprocess.Popen([str(FLEET)],env=dict(os.environ,SFC_SCENE_OBS=channel.name)) as child:
            try:
                if child.wait(timeout=45):
                    raise ValueError('The synthetic fleet producer failed')
            except subprocess.TimeoutExpired:
                child.kill()
                raise
        with tempfile.TemporaryDirectory(dir=OUT) as temporary:
            folder=Path(temporary)
            stats=dict(records=0,errors=0,dropped=0,waiting_dropped=0,waiting=[])
            (folder/'zoom-poses.json').write_text(json.dumps(stats))
            result=channel.collect(folder,child.pid)
            draws=result['draws']
            models=result['models']
            # The synthetic extra passes through both a rejected ship visual
            # (128) and an unowned model selection (2). Neither grants identity.
            if (any(draws[k]!=v for k,v in FLEET_CHECKS.items()) or result['faults']
                    or result['sequence_gaps'] or result['primary_frames']!=7600
                    or result['end_matches_draw']!=7600 or models['calls']!=45623
                    or models['peak_per_scene']!=29 or models['missing_pose']
                    or models['missing_view'] or models['named_same_view']!=15200
                    or models['basenames']!={'dart.mod':15200}
                    or draws['scope_flags']!={'130':7600} or result['suppression_allowed']):
                raise ValueError('Incomplete fleet evidence '+str({k:draws[k] for k in FLEET_CHECKS})+
                                 str((models['basenames'],models['calls'],draws['scope_flags'])))
            index=storage.inspect(folder)
            if index['streams']['owner-draws']['records']!=FLEET_CHECKS['events']:
                raise ValueError('Missing fleet records on disk')
            return FLEET_CHECKS
    finally:
        channel.close()


def content():
    pins=require_qualification()
    if SOURCE.read_text(encoding='utf8')!=source() or OUT.resolve()!=OUT:
        raise ValueError('Staged recorder no longer matches the pinned source')
    binary=inspect_pe.inspect(DLL)
    if (binary['machine']!='x86' or
            sorted(i['name'] for i in binary['exports'])!=['M1StartW','M1Stop']):
        raise ValueError('Unexpected native recorder exports')
    files=[PARENT,PARENT.with_name('native_light_component.def'),SOURCE,DLL,FIXTURE,COMPONENT,FLEET,
           ROOT/'src/transport/live_bridge.py',ROOT/'tools/recon/inspect_pe.py',
           HERE.parent/'zoom_timing.py',ROOT/'artifacts/m1/bin/m1_controller.exe',
           ROOT/'src/rendering/ue/source_reader.py',ROOT/'src/transport/multi_scene.py',
           HERE.parent/'pairing/native_control.py',HERE/'draw_visibility.py',HERE/'native_draws.h',
           ROOT/'tests/test_exclusive_visibility.py',ROOT/'tests/test_exclusive_boundaries.py',
           HERE/'fleet_storage.py',ROOT/'tests/test_exclusive_fleet.py',ROOT/'tests/exclusive_fleet.cpp',
           HERE/'review_delivery.py',HERE/'review_models.py',HERE/'native_models.h',HERE/'native_origins.h',
           ROOT/'tests/test_exclusive_origins.py',ROOT/'tests/test_exclusive_missions.py',
           HERE/'review_turnover.py',HERE/'verify_turnover.py',HERE/'verify_instances.py',
           HERE.parent/'pairing/audit_missions.py',HERE.parent/'pairing/audit_zoom.py',
           HERE/'review_geometry.py',HERE.parent/'pairing/review_ship_spans.py',
           ROOT/'tests/test_exclusive_geometry.py',
           ROOT/'tests/test_exclusive_delivery.py',ROOT/'tests/test_exclusive_models.py',
           HERE/'review_startup.py',HERE/'review_origins.py',ROOT/'src/rendering/ue/prepared_break.py',
           ROOT/'src/assets/sfc_mod_geometry.py',ROOT/'src/assets/mesh_decode.py',ROOT/'tools/m1_component/analyze_live_camera.py',
           HERE.parent/'pairing/layer_survey.py',HERE.parent/'pairing/observe_layers.py']
    files.extend(ROOT/'tests'/name for name in ('exclusive_component.cpp','exclusive_observation.cpp',
                 'test_exclusive_stage.py','test_exclusive_observation.py','test_exclusive_launcher.py'))
    files.extend(HERE/name for name in ('native_observation.h','observation.py','stage_observation.py',
                 'verify_observation.py','observe_scene.py','review_observation.py','check.cmd','build_observation.ps1'))
    for exe in (FIXTURE,COMPONENT,FLEET,DLL):
        deps=exe.with_suffix('.json')
        files.append(deps)
        data=json.loads(deps.read_bytes())['Data']
        includes={Path(s).resolve() for s in data['Includes']}
        if HERE/'native_observation.h' not in includes or (exe==COMPONENT and SOURCE not in includes):
            raise ValueError('Missing expected trial dependency')
        files.extend(f for f in includes if f.is_relative_to(ROOT))
    return dict(schema=5,client=client_proof(b.TEST/'StarFleetOP.exe'),
                parent=pins['component_sha256'],observer=binary['sha256'],
                files=inventory(files,ROOT),mode='passive',suppression=False)


def key(proof):
    return hashlib.sha256(json.dumps(proof,sort_keys=True).encode()).hexdigest()


def verify():
    require_ue_space(ROOT/'artifacts',storage.RESERVATION)
    proof=json.loads(POINTER.read_bytes())
    digest=key(proof)
    if (proof!=json.loads((LAB/'receipts'/(digest+'.json')).read_bytes()) or
            proof['inputs']!=content() or proof['callbacks']!=CALLBACKS or proof['models']!=MODEL_CHECKS or
            proof['fleet']!=FLEET_CHECKS or proof.get('origins')!=ORIGIN_CHECKS or
            proof['samples'].get('records')!=10 or sha(IN_GAME)!=proof['inputs']['parent']):
        raise ValueError('Observer preflight changed. Rebuild and verify offline before use.')
    return dict(receipt=digest,**{k:v for k,v in proof['inputs'].items() if k!='files'})


def qualify():
    preflight(storage.RESERVATION)
    before=content()
    for name in ('stage','observation','launcher','boundaries','visibility','delivery',
                 'models','geometry','fleet','origins','missions'):
        subprocess.run([sys.executable,'-B',ROOT/f'tests/test_exclusive_{name}.py'],check=True,timeout=30)
    proof=dict(inputs=before,samples=fixture(FIXTURE),callbacks=callback_fixture(),
               models=callback_fixture(extras=True),origins=callback_fixture(origins=True),fleet=fleet_fixture())
    if content()!=before:
        raise ValueError('A trial input changed during qualification')
    record=LAB/'receipts'/(key(proof)+'.json')
    if not record.exists():
        freeze(record,proof)
    if json.loads(record.read_bytes())!=proof:
        raise ValueError('Unexpected existing receipt')
    temp=POINTER.with_suffix('.new')
    freeze(temp,proof)
    temp.replace(POINTER)
    print(json.dumps(dict(verify(),samples=proof['samples'],callbacks=proof['callbacks'],models=proof['models'],origins=proof['origins'],fleet=proof['fleet'])))


if __name__=='__main__':
    if sys.argv[1:]==['--qualify']:
        qualify()
    elif not sys.argv[1:]:
        print(json.dumps(verify()))
    else:
        raise SystemExit('Usage: verify_observation.py [--qualify]')
