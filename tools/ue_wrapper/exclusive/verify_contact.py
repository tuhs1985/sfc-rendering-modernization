"""One sealed proof for the passive OP control. No staging or execution by default."""
import json
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile

import stage_contact as stage
from stage_contact import HERE,ROOT,OUT,FIXTURE,ADDON,EXE,sha,graphics
import verify_observation as scene
import verify_operations as prior
from verify_operations import deps,freeze,inventory
import operation_trace as op
import stage_source_recovered as recovered
import stage_source_ink as ink
from operation_trace import demand
from contact_trace import Contact,WorldContact,EffectsContact,records,RESERVE
from review_contact import analyze,views
from world_commands import Samples,fingerprint
from draw_visibility import journal

CURRENT=OUT/'qualified.json'
NEEDED=scene.storage.RESERVATION+op.RESERVATION+RESERVE
CONTROL=ROOT/'artifacts/engine-pairing/native-control.json'
DEPENDENCIES=('DDraw.dll','D3DImm.dll','dgVoodoo.conf')
SAMPLES=('20270101-181415-254161-in-game','20270101-062330-635729-in-game')


def hidden(folder):
    pins=json.loads(CONTROL.read_bytes())['test']
    for name in DEPENDENCIES:
        src=stage.b.TEST/name
        demand(src.resolve()==src and sha(src)==pins[name].lower(),'Wrong hardware dependency')
        dst=folder/name
        shutil.copyfile(src,dst)
        demand(sha(dst)==sha(src),'Damaged hardware fixture')
    path=folder/FIXTURE.name
    shutil.copyfile(FIXTURE,path)
    demand(sha(path)==sha(FIXTURE),'Different OP fixture')
    return path


def exercise(mode):
    with tempfile.TemporaryDirectory(dir=OUT,prefix='control-') as directory:
        folder=Path(directory)
        binary=hidden(folder) if mode=='hardware' else FIXTURE
        outer=scene.Observation()
        try:
            extended=mode=='effects'
            sampled_world=extended or mode=='world'
            source=(EffectsContact if extended else WorldContact if sampled_world else Contact)(outer.name)
            try:
                env={k:v for k,v in os.environ.items() if not k.upper().startswith('SFC_')}
                env.update(SFC_SCENE_OBS=outer.name,SFC_CONTACT_OBS=source.name)
                if mode not in ('normal','world','effects'):
                    env[{'fail':'SFC_CONTACT_FIXTURE_FAIL','stress':'SFC_CONTACT_BENCH',
                         'hardware':'SFC_CONTACT_FIXTURE_HAL'}[mode]]='1'
                with subprocess.Popen([str(binary),'--origins'],cwd=folder,env=env,
                        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                        creationflags=subprocess.CREATE_NO_WINDOW) as p:
                    try:
                        text=p.communicate(timeout=45)[0].decode(errors='replace')
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.communicate()
                        raise
                    demand(not p.returncode and 'PASS staged callbacks' in text,
                           f'Fixture {mode}, exit {p.returncode}: {text[-500:]}')
                    data,info=outer.read_closed(p.pid)
                    draws=outer.read_draws(p.pid)
                    packed,meta=source.snapshot(p.pid,info)
                    samples=Samples(effects=extended) if sampled_world else None
                    report=analyze(records(packed,meta),meta,journal(data,draws),samples=samples)
            finally:
                source.close()
        finally:
            outer.close()
    demand('OP_WORLD_CONTROL 15' in text,'Missing shape and glyph controls')
    demand('OP_EFFECTS_CONTROL 13 96 4096 1024' in text,'Missing direct primitive or limit controls')
    if sampled_world:
        trial=report['commands']
        ref=fingerprint(bytes([*range(11),255]))
        sampled=[op for view in samples.items.values() for op in view['operations']]
        commands=[op for op in sampled if op['kind']=='letter']
        # The first shield selects the next eligible view as well. Only the
        # first view contains a grid and shield in this callback fixture.
        if extended:
            demand(trial['direct_origins']['152']==1 and trial['direct_origins']['0']==1 and
                   trial['producers']['152']['atlas']=='lead' and
                   trial['producers']['200']['atlas']=='unidentified' and
                   not trial['mixed_batches'] and all(o['binding'] is not None for o in sampled[:4]) and
                   all(o['topology']==4 and len(o['points'])==6 for o in sampled[2:4]),
                   'Missing caller or binding, changed vertices or mixed draws')
        expected=['grid','shield']+(['site_152','unidentified'] if extended else [])
        demand([view['reason'] for view in samples.items.values()]==[1,3] and
               [len(view['operations']) for view in samples.items.values()]==[8+2*extended,6] and
               [op['kind'] for op in sampled]==expected+['letter']*12 and
               [p[0] for p in sampled[1]['points']]==[0,1,2,0,2,3] and
               sampled[0]['points'][0][1:5]==(8.,8.,0.25,0xff112233) and
               trial['geometry']=={k:1 for k in expected} and trial['vertices']==8+12*extended,
               'Unexpected projected commands '+str(trial))
        demand(trial['samples']==2 and trial['letters']==len(commands)==12 and
               all(op['kind']=='letter' and op['key']==ref and op['clip']==(0,0,1920,1080) and
                   op['colour']==9 for op in commands) and trial['rejections']==dict(destination=6),
               'Unexpected world journal '+str(trial))
    report['storage']={k:meta[k] for k in ('bytes','compressed','events')}
    events,stats=report['events'],report['counts']
    n=82500 if mode=='stress' else 0
    failed=mode=='fail'
    world=int(sampled_world)
    more=2*int(extended)
    demand(report['gaps']==dict(source_placement=10,**({'source_pairing':54} if failed else {}))
           and not any(report['limits'].values()) and events['open']==events['closed']==8 and
           events['placed']==events['listed']==stats['lists_returned']==20 and
           events['pass']==events['selected']==40 and stats['pass_failures']==20*failed and
           stats['linked']==stats['lists_linked']==10 and stats['fragment_placements']==4 and
           stats['bind_api_failed']==8 and stats['bind_wrapper_true']==16 and
           events['glyph']==48 and events['glyph_miss']==24 and
           report['text']['details']==dict(front=8,back=40,negative_coordinate=16,offset=40,
                                          **{'555':24,'565':24}) and
           report['text']['rejected']==dict(destination=8,pitch=8,no_lock=8) and
           stats['lock_depth_changes']==events['surface']==48 and
           events['device']==events['result']==events['applied']==stats['matched_extents']==6+n+2*world+more and
           stats['accepted_fans']==66+n*8+world+more and events['accepted']==41+n+2*world+more and
           stats['indices']==396+48*n+6*(world+more) and stats['range_units']==396+48*n+8*world+6*more and
           report['returns']=={('8876086c' if failed else '00000000'):6+n+2*world+more},
           f'Unexpected {mode} contact outcomes: {report}')
    if mode=='hardware':
        pixels=re.findall(r'CONTACT_GPU (\d+) (\d+) (\d+)',text)
        demand(len(pixels)==1,'Missing GPU output')
        frames,exact,coloured=map(int,pixels[0])
        demand(frames==6 and exact==6*64*48 and 0<coloured<exact,'Invalid hardware readback')
        report['pixels']=dict(frames=frames,matched=exact,nonzero=coloured)
    if mode=='stress':
        pairs=[tuple(map(int,p)) for p in re.findall(r'OP_COST (\d+) (\d+) (\d+)',text)]
        demand(len(pairs)==64 and all(min(a,b)>0 and hz==info['hz'] for a,b,hz in pairs),
               'Invalid timing control')
        delta=sorted((b-a)*1000/hz for a,b,hz in pairs)
        report['timing_ms']=dict(pairs=len(delta),per_pair_fans=10000,draws=1250,
            median=median(delta),p95=delta[60],worst=delta[-1])
    return report


# Closed controls. The game launcher never executes a fixture or reads a gameplay replay.
DISPLAY=graphics.RUNS/'20270102-013042-921853-source-fixture'
DEVICE=recovered.BUILD/'test-zumyzbm0'
INK=ink.BUILD/'test-54ju6rzv'


def content():
    old=prior.verify()
    client=stage.check_client()
    graphics.verify_source()
    for binary in (stage.DLL,FIXTURE,EXE,ADDON):
        demand(binary.resolve()==binary and scene.inspect_pe.inspect(binary)['machine']=='x86',
               'Wrong passive architecture or path')
    demand(sorted(e['name'] for e in scene.inspect_pe.inspect(stage.DLL)['exports'])==['M1StartW','M1Stop']
           and sha(stage.DLL)!=old['scene']['observer'] and not old['replacement'] and not old['suppression']
           and sha(ADDON)==sha(DISPLAY/ADDON.name)!=old['addon'] and sha(EXE)==sha(DISPLAY/EXE.name),
           'Unexpected observer or parent proof')
    files=[stage.DLL,FIXTURE,EXE,ADDON,prior.CURRENT,CONTROL,recovered.PIN,
           ink.PIN,scene.PARENT.with_name('native_light_component.def')]
    for name,text in stage.sources().items():
        demand((OUT/name).read_text('utf8')==text,'Rebuild private OP component')
        files.append(OUT/name)
    files+=deps(OUT/'m1.json',stage.SOURCE,HERE/'contact_native.h')
    files+=deps(OUT/'contact.json',OUT/'fixture.cpp',ROOT/'tests/exclusive_contact.h')
    files+=deps(OUT/'gpu.json',ROOT/'tests/exclusive_contact_gpu.cpp',OUT/'contact_setup.inc')
    files+=deps(graphics.BUILD/'route.deps.json',graphics.SOURCE,graphics.BUILD/'source_survey.h')
    files+=deps(graphics.BUILD/'mapped.deps.json',graphics.BUILD/'mapped.cpp',HERE.parent/'pairing/paired_link.h')
    files.extend(HERE/name for name in ('stage_contact.py','contact_origins.py','contact_trace.py','observe_contact.py',
         'verify_contact.py','check_contact.cmd','review_contact.py','build_contact.ps1','source_delta.py',
         'source_records.py','stage_source_load.py','stage_source_callback.py','stage_source.py',
         'source_maps.py','stage_source_recovered.py','stage_source_order.py','verify_operations.py',
         'contact_replay.py','surface_routes.py','stage_source_ink.py','world_commands.py'))
    files.extend(HERE.parent/'gameplay_mcp'/name for name in (
        'recording.py','primary.py','catalog.py','work.py'))
    files.extend(ROOT/'tests'/name for name in ('test_exclusive_contact.py','test_exclusive_effects.py','test_exclusive_contact_replay.py',
                                                'test_exclusive_source_maps.py','test_exclusive_surface_routes.py',
                                                'test_exclusive_source_ink.py','test_exclusive_world_commands.py','exclusive_component.cpp',
                                                'paired_translated.cpp'))
    for folder in (DISPLAY,DEVICE,INK):
        demand(folder.resolve()==folder and folder.is_dir(),'Unexpected control path')
        files.extend(p for p in folder.iterdir() if p.is_file() and p.suffix.lower()!='.log')
    pinned=[p.resolve() for p in files]
    demand(all(p.is_relative_to(ROOT) for p in pinned),'External diagnostic path')
    return dict(parent=old['parent'],scene=old['scene'],operation_receipt=old['receipt'],
                client=client,addon=sha(ADDON),contact=sha(stage.DLL),version=graphics.VERSION,
                native_version=Contact.version,world_version=WorldContact.version,
                effects_version=EffectsContact.version,suppression=False,replacement=False,reserved=NEEDED,
                files=inventory(pinned,ROOT))


def independent():
    route=json.loads((DISPLAY/'observation.json').read_bytes())['route']
    draw=graphics.inspect(DISPLAY,route)
    status=draw['graphics']
    life=draw['lifetime']
    demand(route['fixture'] and draw==json.loads((DISPLAY/'source-check.json').read_bytes()) and
           (status['frames'],status['routes'],status['to_display'])==(6,5,5) and
           (life['initial_open'],life['late_closes'])==(2,2),'Different display control')
    ordered=recovered.check(DEVICE)
    demand(ordered==json.loads((DEVICE/'result.json').read_bytes()) and
           (ordered['source']['lists'],ordered['source']['returned'],ordered['order']['calls'],
            ordered['order']['draws'])==(495,450,459,324),'Different reference control')
    glyphs=ink.check(INK)
    demand(glyphs==json.loads((INK/'result.json').read_bytes()) and
           glyphs['source']['clip_cases']==24576,'Different CPU ink reference')
    checks={}
    for n,name in enumerate(SAMPLES):
        path=ROOT/'artifacts/remix-runtime/runs'/name
        route=json.loads((path/'layer-route.json').read_bytes())
        actual=views(path,route,bool(n))
        primary=actual['summary']['primary']
        demand(actual['scenes']==(4788,3264)[n] and primary['all_positions']==(9319,6420)[n] and
               ('retired_frame' in actual['boundary'])==bool(n) and not actual['enrolled'],
               'MCP recording regression')
        checks[name]=dict(scenes=actual['scenes'],primary=primary,boundary=actual['boundary'])
    return dict(display=DISPLAY.name,reference=DEVICE.name,ordered=ordered['source'],
                ink=INK.name,ink_control=glyphs['source'],mcp=checks)


# Historical proof is for post-exit reads only. Never use its inputs for a launch.
LEGACY='c50023c67d5fabda4de30899b520e41d976ec767b8d94d5fd8f278471e47b02b'


TEXT_ONLY='09a7933597e0bcde9fc124e5635bd33f2adac07f296d765f81c162792bf77f85'


def record(key,*,archive=False):
    demand(re.fullmatch('[a-f0-9]{64}',key),'Bad contact receipt')
    old=archive and key==LEGACY
    text_only=archive and key==TEXT_ONLY
    earlier_world=archive and key in (
        '3386ba7e5489c500746b9f4a9317a3380e138edb368fbfb180cd292e6462745a',
        'cde2998677a6aeb60c91ebcbc6a3620db006d49c1fa0d063767ef1569b29b26d')
    directory=(OUT.with_name('contact') if old else OUT.with_name('contact-002') if text_only else
               OUT.with_name('contact-003') if earlier_world else OUT)
    path=directory/'receipts'/(key+'.json')
    demand(path.resolve()==path,'Linked receipt')
    proof=json.loads(path.read_bytes())
    data=proof['inputs']
    demand(scene.key(proof)==key and data['native_version']==(72 if old else Contact.version) and
           (old or (proof['hardware']['events']['glyph']==48 and
                    proof['hardware']['text']['rejected']==dict(destination=8,pitch=8,no_lock=8))) and
           (old or text_only or (data['world_version']==WorldContact.version and
                                 proof['world']['commands']['letters']>0)) and
           (old or text_only or earlier_world or (data['effects_version']==EffectsContact.version and
                     proof['effects']['commands']['geometry']['site_152']==1 and
                     proof['effects']['commands']['geometry']['unidentified']==1)) and
           data['version']==graphics.VERSION and not data['replacement'] and not data['suppression']
           and data['reserved']==NEEDED and proof['hardware']['pixels']['matched']==18432 and
           proof['fail']['counts']['pass_failures']==20 and proof['stress']['timing_ms']['pairs']==64,
           'Stale or incomplete OP proof')
    return proof


def identity(proof):
    return dict(receipt=scene.key(proof),**{k:v for k,v in proof['inputs'].items() if k!='files'})


def verify():
    proof=json.loads(CURRENT.read_bytes())
    who=identity(proof)
    demand(proof==record(who['receipt']) and proof['inputs']==content(),
           'The OP test, translation controls or parent changed. Repeat private qualification.')
    scene.require_ue_space(ROOT/'artifacts',NEEDED)
    return who


def qualify():
    before=content()
    scene.require_ue_space(ROOT/'artifacts',NEEDED)
    for case in ('exclusive_contact','exclusive_contact_replay','exclusive_world_commands','exclusive_effects','exclusive_source_delta',
                 'exclusive_source_maps','exclusive_source_ink','exclusive_surface_routes',
                 'exclusive_work','exclusive_operations','engine_pairing_recovery'):
        # Several modules have no __main__. Discover each suite explicitly.
        subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(ROOT/'tests'),
                        '-p','test_'+case+'.py'],check=True,timeout=75)
    proof=dict(inputs=before,controls=independent())
    for mode in ('normal','fail','hardware','stress','world','effects'):
        proof[mode]=exercise(mode)
    demand(before==content(),'Inputs changed during the passive check')
    key=scene.key(proof)
    path=OUT/'receipts'/(key+'.json')
    if not path.exists():
        freeze(path,proof)
    demand(record(key)==proof,'Changed OP test evidence')
    pending=CURRENT.with_suffix('.new')
    freeze(pending,proof)
    pending.replace(CURRENT)
    return verify()


if __name__=='__main__':
    args=sys.argv[1:]
    if args not in ([],['--qualify']):
        raise SystemExit('Usage: verify_contact.py [--qualify]')
    result=qualify() if args else verify()
    print(json.dumps({k:v for k,v in result.items() if k!='scene'},indent=2))
