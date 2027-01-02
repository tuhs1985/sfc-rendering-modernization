"""Actual native receiver gate driven by synthetic source rows; never launches SFC."""
import argparse,hashlib,json,os,struct,subprocess,sys,time
from pathlib import Path
from qualify_registry import ROOT,source_row,runtime_exe
for part in ('src/rendering/ue','src/rendering','src/transport','src/assets','src/runtime'):
    sys.path.insert(0,str(ROOT/part))
from scene_receiver import Receiver
from live_owner_timing import initialize
from runtime_context import CONTEXT
from native_output_service import AdditiveSourceService,ReplacementSourceService,additive_environment,replacement_environment,CohortSourceService,cohort_environment
import multi_scene as wire

QUALIFICATION=ROOT/'artifacts/ue-foundation/native-insertion/qualification.json'

def simulator_presentation(duplex,exe,fixture,output):
    if not duplex:
        return 'offscreen'
    lab=ROOT/'artifacts/engine-pairing/duplex'
    renderer=lab/'package/Windows/SFCUEWrapper/Binaries/Win64/SFCUEWrapper-Win64-Shipping.exe'
    if (exe.resolve()!=renderer or fixture.resolve()!=lab/'bin/simulator.exe' or
            not output.resolve().is_relative_to(lab/'runs')):
        raise ValueError('Duplex presentation requires the isolated synthetic pair')
    return 'synthetic-duplex'

def qualification_files():
    files=list((ROOT/'src/rendering/ue').glob('*.h'))
    files += [ROOT/path for path in (
        'src/rendering/ue/native_output_service.py','src/rendering/ue/source_service.py',
        'src/rendering/ue/background_preparation.py','src/rendering/ue/scene_definition.py','src/rendering/ue/roughness_preparation.py',
        'src/rendering/ue/enhancement_store.py','src/rendering/ue/prepared_materials.py','src/rendering/ue/prepared_geometry.py',
        'src/rendering/ue/prepared_damage.py','src/rendering/ue/triangle_geometry.py',
        'src/assets/sfc_mod_materials.py','src/assets/break_scene.py','src/assets/damage_mapping.py',
        'src/rendering/ue/source_reader.py','src/rendering/ue/damage_projection.py',
        'src/rendering/ue/damage_projection_alignment.py','src/rendering/ue/damage_surface.py',
        'src/rendering/ue/damage_footprint.py','src/rendering/ue/curved_layout.py',
        'src/rendering/ue/break_materials.py','src/rendering/ue/break_preload.py','src/rendering/ue/prepared_break.py','src/rendering/ue/deferred_library.py','src/rendering/ue/damage_library.py',
        'src/rendering/ue/damage_lookup.py','src/assets/sfc_mod_geometry.py',
        'src/rendering/ue/damage_surface_preparation.py','src/rendering/ue/deferred_surface.py','src/transport/multi_scene.py','src/rendering/ue/appearance_profile.py','src/transport/source_scene_view.h','src/transport/source_target_view.h',
        'src/transport/source_damage_view.h','src/transport/source_damage.py','src/assets/damage_resources.py',
        'src/transport/source_scene_channel.h','src/transport/source_effect_light_view.h','src/transport/effect_light_source.py','src/transport/light_transport.py',
        'tools/d3d9_proof/game_output_wire.h','tools/d3d9_proof/game_output_writer.h',
        'tools/native_insertion/gate_contract.h','tools/native_insertion/gate_wait.h','tools/native_insertion/gate_diagnostics.h',
        'tools/native_insertion/cohort_contract.h','tools/native_insertion/gate_fixture.h',
        'tools/remix_runtime/d3d9_game_receiver.h','tools/remix_runtime/ship_replacement_compositor.h',
        'tools/remix_runtime/ship_triangle_geometry.h','tools/remix_runtime/ship_triangle_shader.h',
        'tools/remix_runtime/ship_triangle_coverage.h','tools/remix_runtime/ship_crease_cpu.h',
        'tools/remix_runtime/ship_interior_aa.h','tools/remix_runtime/ship_interior_aa.hlsl',
        'tools/ue_wrapper/build_interior_aa.py','tools/ue_wrapper/check_smaa.py',
        'tools/remix_runtime/return_addon.cpp','tools/m1_component/m1_component.cpp',
        'tools/m1_component/m1_live_scene.h','tools/m1_component/m1_break_scene_methods.h',
        'tools/m1_component/m1_budget_mesh.h','tools/scene_bridge/asset_stream.h',
        'src/transport/asset_stream.py','src/transport/live_scene.py','src/transport/scene_receiver.py',
        'src/assets/mesh_decode.py','src/assets/asset_budget.py',
        'tools/remix_runtime/source_timing_fixture.h','tests/ue_native_gate_fixture.cpp','tests/ue_triangle_reference.h',
        'artifacts/ue-foundation/gpu-exchange/ue_native_gate_fixture.exe',
        'artifacts/ue-foundation/gpu-exchange/ue_output_receiver.exe',
        'artifacts/remix-runtime/return-bin/SFCRemixReturn.dll',
        'artifacts/remix-runtime/native-light-tests/m1_light_component.dll')]
    return {str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in files}

def appearance_contract():
    from appearance_profile import contract_fingerprint
    return contract_fingerprint()

def require_native_qualification(replacement=False):
    path=QUALIFICATION.with_name('replacement-qualification.json') if replacement else QUALIFICATION
    q=json.loads(path.read_text())
    if q.get('result')!=('UE_REPLACEMENT_NATIVE_GATE_QUALIFIED' if replacement else 'UE_ADDITIVE_NATIVE_GATE_QUALIFIED') or q.get('files')!=qualification_files() or q.get('appearance_contract')!=appearance_contract():
        raise ValueError('UE additive native qualification is stale; rerun the standalone gate checkout')
    return q


def require_cohort_qualification(replacement=False):
    mode='replacement' if replacement else 'additive'
    path=QUALIFICATION.with_name(f'cohort-{mode}-qualification.json')
    q=json.loads(path.read_text())
    receipt=ROOT/'artifacts/ue-foundation/Shipping/build-receipt.json'
    expected='UE_REPLACEMENT_NATIVE_GATE_QUALIFIED' if replacement else 'UE_ADDITIVE_NATIVE_GATE_QUALIFIED'
    if (q.get('result')!=expected or not q.get('cohort_test') or
        not q.get('primary_world_rendering_disabled') or q.get('files')!=qualification_files() or q.get('appearance_contract')!=appearance_contract() or
        q.get('native_package_receipt')!=hashlib.sha256(receipt.read_bytes()).hexdigest() or
        (replacement and (q.get('requested_owners',0)<6 or q.get('seen_owners')!=q.get('requested_owners') or
            q.get('commits',0)<=0 or q.get('suppressed',0)<=0 or q.get('invalid')!=0 or q.get('partial')!=0))):
        raise ValueError(f'UE cohort {mode} qualification is stale; rerun the standalone cohort checkout')
    return q


def diagnostic_receipt(exe):
    # Both the package launcher and the direct Win64 binary are accepted.
    binary=runtime_exe(exe)
    windows=next((path for path in binary.parents if path.name.lower()=='windows'
                  and path.parent.name.lower()=='package'),None)
    receipt=windows.parent.parent/'build-receipt.json' if windows else None
    result=dict(native_package_receipt=None,native_package_receipt_path=str(receipt) if receipt else None,
                native_package_receipt_status='unknown-layout')
    if receipt:
        try:
            result['native_package_receipt']=hashlib.sha256(receipt.read_bytes()).hexdigest()
            result['native_package_receipt_status']='present'
        except FileNotFoundError:
            result['native_package_receipt_status']='missing'
        except OSError:
            result['native_package_receipt_status']='unreadable'
    return result


def fixture_damage_bounds(mesh,refs):
    """Only transform fixture bytes. Original packets and associations stay untouched."""
    import math
    header=struct.unpack_from('<64I',mesh)
    if header[29]!=1:
        # Explicit fixture-only bounds where the archived packet predates capture.
        data=bytearray(mesh)
        xs=[struct.unpack_from('<f',data,256+i*12)[0] for i in range(header[16])]
        if not xs or not all(map(math.isfinite,xs)) or max(xs)<=min(xs):
            raise ValueError('Invalid fixture damage extent')
        struct.pack_into('<2fI',data,27*4,max(xs),min(xs),1)
        struct.pack_into('<I',data,12,0);check=2166136261
        for byte in data:check=((check^byte)*16777619)&0xffffffff
        struct.pack_into('<I',data,12,check);mesh=bytes(data)
        references=json.loads(refs);references['packet_fnv1a']=check;refs=json.dumps(references).encode()
    return mesh,refs


class FixtureFeed:
    """Withhold only new transfers. A stream owns its slot through final acknowledgement."""
    def __init__(self,channel,pending,streaming,late_revision):
        self.channel=channel
        self.pending=pending
        self.streaming=streaming
        self.late_revision=late_revision
        self.wait_for_layout=None
        self.streams={}
        self.release=None

    def __call__(self):
        from asset_stream import descriptor,SLOT_BYTES
        for slot in range(4):
            generation,ack=struct.unpack('<2I',self.channel.read(256+slot*64,8))
            if generation!=ack:continue
            state=self.streams.get(slot)
            if state and state[4]==len(state[0])+len(state[1]):
                del self.streams[slot]
                state=None
            release=None
            if state is None:
                if not self.pending:continue
                if self.pending[0][3]==self.late_revision:
                    import native_gate
                    raw=self.channel.read(native_gate.OFFSET,256)
                    if not any(raw[:4]):continue
                    evidence=native_gate.header(raw)
                    if evidence['commits']<20:continue
                    if self.wait_for_layout and not self.wait_for_layout():continue
                    release=dict(commits_before_release=evidence['commits'],frame=evidence['frame'],
                                 owner=self.pending[0][2],revision=self.late_revision,slot=slot)
                state=[*self.pending.pop(0),0]
                if self.streaming:self.streams[slot]=state
            mesh,refs,owner,revision,offset=state
            payload=mesh+refs
            if self.streaming:
                payload=payload[offset:offset+SLOT_BYTES]
                header=descriptor(generation+1,ack,len(payload),len(mesh),owner,revision,len(refs),offset)
            else:
                if len(payload)>SLOT_BYTES:raise ValueError('Fixture transfer exceeds existing slot')
                header=struct.pack('<6I',generation+1,ack,len(mesh),len(refs),owner,revision)
            self.channel.write(65536+slot*SLOT_BYTES,payload)
            self.channel.write(256+slot*64,header)
            state[4]+=len(payload)
            if release:self.release=release


def run(exe,scene,consumer,fixture,output,*,replacement=False,disconnect=False,lifetimes=False,cohort=False,missing_member=False,owners=2,secondary_scene=None,late_member=False,oracle=False,resize=False,cohort_lifetimes=False,trace_mode='off',passive_ms=0,pipeline_timing=False,ue_latency='default',compact_viewer=False,no_main_view=False,readiness_probe=False,main_view_baseline=False,admission_probe=False,native_admission_probe=False,viewport=False,unavailable_member=False,appearance_profile=None,appearance_live_check=False,comparison_check=False,damage_check=False,break_models=False,mapped_fixture=False,simulation=None):
    if simulation is not None and not (mapped_fixture and no_main_view and appearance_profile):
        raise ValueError('Simulator requires isolated profiled streaming without a main scene view')
    expected_presentation=simulator_presentation(getattr(simulation,'duplex_proof',False),exe,fixture,output)
    if mapped_fixture and not (break_models and cohort and replacement and appearance_profile):
        raise ValueError('Mapped loading fixture needs profiled streaming replacement cohort')
    if comparison_check and (not cohort or not replacement or not appearance_profile):raise ValueError("Comparison fixture requires profiled replacement cohort")
    if unavailable_member:
        if not cohort or not replacement or any((cohort_lifetimes,lifetimes,late_member,disconnect,resize,viewport)):
            raise ValueError('Unavailable-member fixture needs standalone replacement cohort')
        missing_member=True
    if viewport and (not cohort or any((cohort_lifetimes,lifetimes,late_member,disconnect))):raise ValueError('Viewport fixture requires a separate cohort checkout')
    if trace_mode not in ('off','cpu','gpu'):raise ValueError('Unknown bounded trace mode')
    if ue_latency not in ('default','no-lag','gpu-complete'):raise ValueError('Unknown UE-only latency experiment')
    if not 0<=passive_ms<=10000:raise ValueError('Passive publication fixture bound0..10000ms')
    output=output.resolve()
    if simulation is None and output.is_relative_to(ROOT/'artifacts'):
        from experiment_storage import preflight
        preflight()
    output.mkdir(parents=True,exist_ok=False)
    if damage_check and (not cohort or not replacement or not appearance_profile):raise ValueError('Damage fixture requires profiled replacement cohort')
    definition=json.loads(scene.read_text(encoding='utf-8-sig'))
    packet=ROOT/definition['source_packet'];mesh=packet.read_bytes();refs=packet.with_suffix('.json').read_bytes();header=struct.unpack_from('<64I',mesh)
    definition['source_binding']=dict(model=header[10],source=header[12])
    if damage_check or mapped_fixture:
        if mapped_fixture and hashlib.sha256(mesh).hexdigest()!=definition['source_packet_sha256']:
            raise ValueError('Primary capture changed')
        mesh,refs=fixture_damage_bounds(mesh,refs)
        header=struct.unpack_from('<64I',mesh)
    row=source_row(definition,definition['frames'][0],1,1,0)
    row_data=[row]
    if cohort and lifetimes:raise ValueError("Separate cohort and player lifetime fixtures")
    if cohort:
        if not 1<=owners<=256:raise ValueError('Fixture owner count outside source-row budget')
        row_data=[]
        # Grid authored in camera right/up, leaving original captured arrays intact.
        import math
        cols=math.ceil(math.sqrt(owners));view=definition['frames'][0]['view']
        for index in range(owners):
            variant=list(row);variant[1]=row[1]+index;variant[7]=row[7]+index
            dx=(index%cols-(cols-1)/2)*6;dy=(index//cols-(math.ceil(owners/cols)-1)/2)*6
            for axis,word in enumerate((11,15,19)):
                value=struct.unpack('<f',struct.pack('<I',variant[word]))[0]+view[0][axis]*dx+view[1][axis]*dy
                variant[word]=struct.unpack('<I',struct.pack('<f',value))[0]
            if owners>6:
                value=struct.unpack('<f',struct.pack('<I',variant[60]))[0]-cols*10
                variant[60]=struct.unpack('<I',struct.pack('<f',value))[0]
            row_data.append(variant)
    if lifetimes:
        if not replacement or disconnect:raise ValueError('Lifetime qualification needs replacement without disconnect injection')
        for index in (1,2):
            variant=list(row);variant[1]=row[1]+(1 if index==2 else 0);variant[7]=row[7]+index
            row_data.append(variant)
    secondary_payload=None
    if secondary_scene is not None:
        if not cohort or owners<2:raise ValueError('Mixed scene requires at least two cohort owners')
        other=json.loads(secondary_scene.read_text(encoding='utf-8-sig'))
        other_packet=ROOT/other['source_packet'];other_mesh=other_packet.read_bytes()
        other_refs=other_packet.with_suffix('.json').read_bytes();other_header=struct.unpack_from('<64I',other_mesh)
        if hashlib.sha256(other_mesh).hexdigest()!=other['source_packet_sha256']:raise ValueError('Secondary capture changed')
        secondary_payload=(other_mesh,other_refs)
        for index,variant in enumerate(row_data):
            if index%2:
                variant[5]=other_header[10];variant[6]=other_header[12]
                if break_models and 'break_piece' in json.loads(other_refs):
                    if owners!=2:raise ValueError('One parent and one captured late piece required')
                    variant[1]=other_header[4]
    if cohort_lifetimes:
        if not cohort or not replacement or owners!=2 or secondary_payload is None or any((lifetimes,resize,disconnect,late_member,missing_member)):
            raise ValueError('Cohort lifetime fixture requires two mixed replacement members without other injections')
        # Same-owner revision reuse, same-owner new content, then recycled anchor
        # and non-anchor slots. Native source chooses two active rows per stage.
        for index in range(2,6):
            variant=list(row_data[0 if index<5 else 1]);variant[7]=row[7]+index
            if index in (3,4):
                variant[5]=other_header[10];variant[6]=other_header[12]
            if index==5:variant[5]=header[10];variant[6]=header[12]
            if index>=4:variant[1]=row[1]+index-2
            row_data.append(variant)
    if late_member and (not cohort or owners<2):raise ValueError("Late member needs multiple cohort owners")
    capture_rows=list(row_data)
    if missing_member:
        if not cohort:raise ValueError('Omitted-member fixture requires explicit cohort mode')
        unknown=list(row_data[0]);unknown[1]=row[1]+owners;unknown[7]=row[7]+owners
        # First native wrapper is deliberately not part of the completed image.
        # No geometry/catalogue is supplied for this owner.
        row_data.insert(0,unknown)
    if simulation is not None:
        simulation.prepare(output,row_data)
    rows=output/'rows.bin';rows.write_bytes(b''.join(struct.pack('<96I',*r) for r in row_data))
    from asset_budget import DEFAULT_BUDGET
    # Debris fixtures must negotiate the same source stream as normal play,
    # even when an individual captured piece fits a single slot.
    streaming=break_models or len(mesh)+len(refs)>2*1024*1024 or bool(secondary_payload and sum(map(len,secondary_payload))>2*1024*1024)
    receiver=Receiver(break_models=break_models,retain_assets=False,asset_budget=DEFAULT_BUDGET if streaming else None);native=None;service=None;live_control=None;live_updated=False
    try:
        channel=receiver.channel;initialize(channel,persistent=True);wire.initialize(channel)
        from light_transport import initialize_native
        initialize_native(channel,observe_effects=True)
        channel.write(12,struct.pack('<I',1))
        pending=[]
        if streaming:pending.append((mesh,refs,header[4],definition['asset']['revision']))
        else:
            channel.write(65536,mesh+refs)
            channel.write(256,struct.pack('<6I',1,0,len(mesh),len(refs),header[4],definition['asset']['revision']))
        if lifetimes or cohort:
            for index,variant in enumerate(capture_rows[1:],1):
                captured_mesh,captured_refs=secondary_payload if secondary_payload and (index in (1,3,4) if cohort_lifetimes else index%2) else (mesh,refs)
                clone=bytearray(captured_mesh);struct.pack_into('<I',clone,16,variant[1])
                checksum=2166136261
                for offset,byte in enumerate(clone):checksum=((checksum^(0 if 12<=offset<16 else byte))*16777619)&0xffffffff
                struct.pack_into('<I',clone,12,checksum)
                associations=json.loads(captured_refs);associations.update(owner_epoch=variant[1],packet_fnv1a=checksum)
                if break_models and 'break_piece' in associations:
                    associations['break_piece']['owner_epoch']=variant[1]
                    if 'break_damage' in associations:
                        associations['break_damage']['owner_epoch']=variant[1]
                references=json.dumps(associations).encode()
                pending.append((bytes(clone),references,variant[1],variant[7]))
        if unavailable_member:
            from qualify_asset_isolation import clone as clone_transfer
            bad,badrefs=clone_transfer(mesh,refs,unknown[1])
            missing=badrefs['groups'][0]['primary']
            badrefs['resources']=[item for item in badrefs['resources'] if item['id']!=missing]
            pending.insert(0,(bad,json.dumps(badrefs).encode(),unknown[1],unknown[7]))
        feed=FixtureFeed(channel,pending,streaming,capture_rows[-1][7] if late_member else None)
        if late_member and damage_check:
            from check_progressive_gpu import FirstApplied
            feed.wait_for_layout=FirstApplied(output, row_data[0][1])
        env={k:v for k,v in os.environ.items() if not k.startswith('SFC_')};env=(replacement_environment if replacement else additive_environment)(env)
        if CONTEXT.release and CONTEXT.package_root.name=='SFCUE':
            env['SFC_UE_PLAYER']='1'
        if appearance_profile:
            from appearance_profile import load as load_appearance
            load_appearance(appearance_profile)
            if cohort and replacement and not resize:env['SFC_UE_EDGE_SNAPSHOT']=str(output/'edge.rgba')
            env['SFC_UE_APPEARANCE_PROFILE']=str(appearance_profile.resolve())
        if appearance_live_check or comparison_check:
            if not appearance_profile:raise ValueError('Live fixture requires its explicit appearance profile')
            from qualify_live_appearance import Channel
            live_control=Channel();live_profile=load_appearance(appearance_profile);live_control.publish(live_profile)
            env['SFC_UE_APPEARANCE_LIVE']=live_control.name
            if cohort and replacement and os.environ.get('SFC_TEST_AA_CYCLE')=='1':
                env['SFC_TEST_AA_CHANNEL']=live_control.name
            cycle_comparison=comparison_check and 'SFC_TEST_AA_CHANNEL' in env
            comparison_steps=(5,25,50) if cycle_comparison else (20,30,40)
            separations=(4,6) if cycle_comparison else (16,24)
            if comparison_check:env['SFC_UE_COMPARISON']='1'
            comparison_stage=0
        if cohort:
            env=cohort_environment(env,replacement=replacement)
            if os.environ.get('SFC_UE_OWNER_DIAG'):env['SFC_UE_OWNER_DIAG']=os.environ['SFC_UE_OWNER_DIAG']
        if break_models:env['SFC_DAMAGE_TEXTURES']='1'
        if damage_check:env.update(SFC_DAMAGE_TEXTURES='1',SFC_UE_DAMAGE_FIXTURE='1')
        if pipeline_timing:
            env['SFC_UE_STAGE_TRACE']=str(output.resolve())
            if os.environ.get('SFC_UE_FIXTURE_ZOOM')=='1':env['SFC_UE_FIXTURE_ZOOM']='1'
        if simulation is not None and simulation.costs:
            env.update(SFC_UE_STAGE_TRACE=str(output.resolve()),SFC_SIM_COSTS='1')
        if simulation is not None and simulation.settle:
            env['SFC_SIM_SETTLE']=str(simulation.settle)
        if viewport:env['SFC_UE_VIEWPORT_FIXTURE']='1'
        if native_admission_probe:env['SFC_NATIVE_GATE_DIAGNOSTICS']='1'
        env.update(SFC_REMIX_CALIBRATION_SCENE=receiver.name,SFC_D3D9_MULTISCENE='1',SFC_D3D9_SOURCE_TIMING='1',SFC_D3D9_LIVE_TIMING='1',
                   SFC_D3D9_FIXTURE_ROWS=str(rows),SFC_PIPELINE_MODE='diagnostic',SFC_PLAY_SESSION='0',SFC_UE_NATIVE_FIXTURE_PHASES='1' if replacement else '0',
                   SFC_UE_NATIVE_FIXTURE_TIMING='1' if pipeline_timing else '0',SFC_UE_COHORT_FIXTURE_LIFETIMES='1' if cohort_lifetimes else '0',SFC_UE_NATIVE_FIXTURE_LIFETIMES='1' if lifetimes else '0',SFC_UE_NATIVE_FIXTURE_OWNERS=str(owners if cohort else 1))
        if oracle:
            if resize:raise ValueError('Current bounded oracle requires fixed1280x720 native target')
            if not cohort or not replacement or owners>6:raise ValueError('Bounded oracle requires replacement cohort up to six owners')
            env['SFC_UE_NATIVE_FIXTURE_ORACLE']=str(output/'oracle')
        if resize and (not cohort or disconnect or lifetimes):raise ValueError('Resize fixture needs explicit cohort without other lifecycle injection')
        with (output/'native.log').open('wb') as log:
            native=subprocess.Popen([str(fixture.resolve()),str(output/'native')]+(['--disconnect'] if disconnect else ['--resize'] if resize else []),env=env,stdout=log,stderr=subprocess.STDOUT)
            if cohort:
                service=CohortSourceService(receiver,CONTEXT.game_root,native.pid,output/'service',runtime_exe(exe),consumer=consumer,
                    world_offset=(0,0,0) if replacement else (-15.897722721099854,0,0),environment=env,replacement=replacement)
            elif replacement:
                service=ReplacementSourceService(receiver,CONTEXT.game_root,native.pid,output/'service',runtime_exe(exe),consumer=consumer,environment=env)
            else:
                service=AdditiveSourceService(receiver,CONTEXT.game_root,native.pid,output/'service',runtime_exe(exe),consumer=consumer,
                                              world_offset=(-15.897722721099854,0,0),environment=env)
            layout_trace=None
            if late_member and damage_check:
                from layout_trace import LayoutTrace
                layout_trace=LayoutTrace(service)
            if simulation is not None:
                service.pace_offscreen=True
            args=service.arguments()+['-SFCDiagnostics',f'-SFCOutput={output}']
            if (damage_check or break_models) and (simulation is None or simulation.damage_log):
                args.append('-SFCDamageTelemetry')
            if ue_latency!='default':
                values='r.OneFrameThreadLag=0'+(',r.FinishCurrentFrame=1' if ue_latency=='gpu-complete' else '')
                args+=[f'-ForceDPCVars={values}',f'-ABSLOG={output/"engine.log"}']
            if admission_probe:args+=['-SFCAdmissionProbe']
            if main_view_baseline:args+=['-SFCMainViewBaseline']
            if readiness_probe:args+=['-SFCReadinessProbe',f'-ABSLOG={output/"engine.log"}']
            if no_main_view:args+=['-SFCNoMainView']
            if compact_viewer:
                args=[a for a in args if not a.startswith(('-ResX=','-ResY='))]+['-ResX=64','-ResY=64']
            if trace_mode!='off':
                args+=[f'-trace={trace_mode},frame,bookmark',f'-tracefile={output/"runtime.utrace"}','-tracetailmb=16',f'-ABSLOG={output/"engine.log"}']
                if trace_mode=='cpu':args+=['-statnamedevents']
            service.process=subprocess.Popen(args,env=service.environment,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if simulation is not None and simulation.costs:
                simulation.start(output,native.pid,service.process.pid)
            passive_release=time.monotonic()+passive_ms/1000
            deadline=time.monotonic()+70
            while native.poll() is None:
                if time.monotonic()>deadline:raise TimeoutError('Native gate fixture ceiling')
                if trace_mode!='off' and (output/'runtime.utrace').exists() and (output/'runtime.utrace').stat().st_size>64*1024**2:
                    raise ValueError('Explicit trace exceeds64MiB fixture bound')
                try:
                    if time.monotonic()>=passive_release:
                        service.poll()
                        if simulation is not None and simulation.costs:
                            simulation.observe(service,time.monotonic())
                        if layout_trace:layout_trace.observe(service)
                        feed()
                    if comparison_check and live_control.word(36)>=1 and service.reader.assets:
                        import native_gate as gate_wire
                        count=gate_wire.header(receiver.channel.read(gate_wire.OFFSET,256))['commits']
                        if comparison_stage<3 and count>=comparison_steps[comparison_stage]*owners:
                            changed=json.loads(json.dumps(live_profile));changed['values'].update(comparison_enabled=comparison_stage<2,comparison_separation=separations[comparison_stage%2])
                            live_control.publish(changed);comparison_stage+=1
                    if appearance_live_check and live_control and not live_updated and live_control.word(36)==1 and service.reader.assets:
                        changed=json.loads(json.dumps(live_profile));changed['values'].update(exposure=1.5,metallic=.25,sky_enabled=True,sky_intensity=.2,filter='Nearest')
                        live_control.publish(changed);live_updated=True
                except RuntimeError as exc:
                    if not disconnect or service.process.poll() is None:raise
                    if not (output/'receiver-exit.txt').exists():(output/'receiver-exit.txt').write_text(str(exc))
                except ValueError:
                    if native.poll() is None and time.monotonic()<deadline:
                        # Native teardown marks the source stopped before its process exits.
                        if struct.unpack('<I',channel.read(wire.OFFSET+32,4))[0]:
                            native.wait(timeout=5);break
                    raise
                time.sleep(.001)
            service.stop()
        if native.returncode:raise RuntimeError((output/'native.log').read_text())
        report=json.loads((output/'native/result.json').read_text())
        report.update(scope='Standalone actual d3d9_game::Receiver Acquire/Commit; no SFC hook or gameplay',service=service.summary())
        if cohort:
            from native_cohort import snapshot
            stats=snapshot(receiver.channel)
            report.update({k:v for k,v in stats.items() if k.startswith(('triangle_','interior_'))})
            interior=int(env.get('SFC_UE_INTERIOR_AA','0'))
            if report['interior_mode']!=interior:
                raise ValueError('Wrong requested interior AA mode')
            cycling='SFC_TEST_AA_CHANNEL' in env
            if (interior or cycling) and not disconnect:
                if not report['interior_applied'] or report['interior_bypassed']:
                    raise ValueError('Interior AA was bypassed')
            elif not interior and report['interior_applied']:
                raise ValueError('Unexpected interior AA')
            if (env.get('SFC_UE_TRIANGLE_COVERAGE')=='1' or cycling) and not disconnect:
                if not report.get('triangle_draws') or report.get('triangle_init_errors') or not report['service'].get('triangle_meshes'):
                    raise ValueError('Triangle coverage requested but the indexed pass failed or never drew')
                if 'TRIANGLE_CHECK samples=' not in (output/'native.log').read_text():
                    raise ValueError('Triangle coverage requires an independently verified sample frame')
            elif env.get('SFC_UE_TRIANGLE_COVERAGE')!='1' and report.get('triangle_draws'):
                raise ValueError('Triangle coverage ran while disabled')
        if simulation is not None:
            simulation.stop()
            if report['seen_owners']!=owners or report['service']['ue_presentation']!=expected_presentation:
                raise ValueError('Incomplete simulator admission or wrong presentation')
            # Diagnostic trials never update player qualification receipts.
            return simulation.finish(output,report)
        if layout_trace:
            report['layout_trace']=layout_trace.save(service.folder)
        if damage_check:
            applied=output/'applied-damage.jsonl'
            events=[json.loads(line) for line in applied.read_text(encoding='utf-8-sig').splitlines()]
            tiers={event['applied_tier'] for event in events}
            # source_timing_fixture advances only row zero. An intentionally
            # omitted row zero must never donate its damage to a valid owner.
            if missing_member:
                if tiers!={-1} or any(e['owner']==unknown[1] for e in events):
                    raise ValueError('Missing member damage leaked into the valid cohort')
            elif not {-1,0,1,2}.issubset(tiers):
                raise ValueError('Damage source progression not applied to UE')
            report['damage_check']=dict(events=len(events),applied_tiers=sorted(tiers),telemetry_bytes=applied.stat().st_size,
                source_scope='Missing row zero, remaining owners undamaged' if missing_member else 'Synthetic native progression and explicit bounds. See applied layout keys for artwork.',
                applied_layouts=sorted({e.get('surface_layout_key') for e in events if e.get('surface_bound') and e.get('surface_layout_key')}))

        if report.get('first_commit_frame'):
            import numpy as np
            steady=report['timing_ms'][report['first_commit_frame']-1:]
            report['fixture_gate_ms']=dict(zip(('median','p95','p99','maximum'),map(float,np.quantile(steady,[.5,.95,.99,1]))))
            report['timing_scope']='Synthetic native Acquire/Commit and diagnostic GPU checks; excludes fixture cadence; not live SFC frame time'

        if lifetimes:
            if report['seen_owners']!=2 or (report['final_owner'],report['final_revision'])!=(row_data[2][1],row_data[2][7]):
                raise ValueError('Native fixture did not commit all source lifetimes')
            if len(service.published)!=3 or len(service.reader.assets)!=1 or row[1] not in service.reader.retired_epochs:
                raise ValueError('Lifetime fixture did not preserve asset reuse/retirement')
        if viewport and (report.get('viewport_commits')!=[12]*5 or report.get('output_generation')!=(2 if resize else 1) or report.get('recreated')!=int(resize)):raise ValueError('Viewport phases recreated native target or failed to resume')
        if resize and (report.get('recreated')!=1 or (report.get('final_width'),report.get('final_height'))!=(1600,900)):
            raise ValueError('Native resize fixture did not recreate the actual target/extent')
        if cohort_lifetimes:
            if report.get('lifecycle_commits')!=[12]*5 or report['seen_owners']!=4 or len(service.published)!=6 or len(service.reader.assets)!=2:
                raise ValueError('Cohort lifetime phases, identities or shared assets did not complete')
            if not {row_data[0][1],row_data[1][1]}<=service.reader.retired_epochs.keys():
                raise ValueError('Recycled cohort slots failed to retire old epochs')
            registry=json.loads((output/'registry-admission.json').read_text())
            if registry['geometry_builds']!=2 or registry['materials']!=2 or report.get('output_generation')!=1:
                raise ValueError('Cohort identity changes rebuilt shared resources or changed output generation')
            report['registry_builds']=registry
            report['retired_owners']=list(service.reader.retired_epochs)
        if pipeline_timing:
            if not report.get('pipeline_ms'):raise ValueError('No independently joined source-to-output timing samples')
            from stage_timing import report as stages
            report['receiver_timing_ms']=stages(output)
            if not report['receiver_timing_ms']['source_to_pool']['samples']:
                raise ValueError('Missing matched receiver stage timestamps')
            import numpy as np
            report['source_to_pool_ready_ms']=dict(zip(('median','p95','p99','maximum'),map(float,np.quantile(report['pipeline_ms'],[.5,.95,.99,1]))))
        report['appearance_profile']=str(appearance_profile) if appearance_profile else None
        report['break_models']=break_models
        report['ue_latency_experiment']=ue_latency
        if comparison_check:
            if comparison_stage!=3 or report.get('comparison_draws',0)<=0 or report.get('suppressed',0)<=0:raise ValueError('Comparison switching failed to exercise both dispositions')
            report['comparison_switching']=True
            report['comparison_separation_change']=list(separations)
            if cycle_comparison:
                modes={int(line.split('=')[1]) for line in (output/'native.log').read_text().splitlines() if line.startswith('COMPARISON_AA mode=')}
                if modes!=set(range(6)):raise ValueError(f'Missing comparison AA modes, saw {modes}')
                report['comparison_aa_modes']=sorted(modes)
        report['explicit_pipeline_timing']=pipeline_timing
        report['passive_publication_ms']=passive_ms
        report['readiness_probe']=readiness_probe
        report['admission_probe']=admission_probe
        report['native_admission_probe']=native_admission_probe
        report['explicit_trace_mode']=trace_mode
        report['compact_viewer_only']=compact_viewer
        report['no_main_view_experiment']=no_main_view
        report['primary_world_rendering_disabled']=(cohort or no_main_view) and not main_view_baseline
        report['cohort_lifetimes']=cohort_lifetimes
        report['viewport_test']=viewport
        report['unavailable_member_test']=unavailable_member
        if unavailable_member:
            failure=service.reader.unavailable_assets.get(unknown[7])
            if not failure or failure['owner_epoch']!=unknown[1] or unknown[7] in service.reader.revisions:
                raise ValueError('Unavailable source member gained a binding or stopped normal admission')
            report['unavailable_member']=failure
        report['resize_test']=resize
        report['lifetime_test']=lifetimes
        report['cohort_test']=cohort
        report['first_member_omitted']=missing_member
        report['requested_owners']=owners if cohort else 1
        report['secondary_scene']=str(secondary_scene) if secondary_scene else None
        late_release=feed.release
        report['late_member_release']=late_release
        if late_member and (late_release is None or late_release['commits_before_release']<20):raise ValueError('Existing members did not render before newcomer admission')
        if secondary_scene and len(service.reader.assets)!=2:raise ValueError('Mixed fixture did not retain two distinct assets')
        if cohort and not cohort_lifetimes and report['seen_owners']!=owners:raise ValueError('Omitted owner incorrectly admitted or qualified owners lost')
        if oracle:
            from qualify_cohort_pixels import qualify
            report['independent_pixels']=qualify(output/'oracle',service.publisher.folder,1280,720)
            report['fixture_oracle_bytes']=sum(p.stat().st_size for p in (output/'oracle').iterdir() if p.is_file())
        report['files']=qualification_files()
        report['appearance_contract']=appearance_contract()
        if 'SFC_TEST_AA_CHANNEL' in env:
            if live_control.word(56)!=0x41410000 or live_control.word(60)!=63:
                raise ValueError('Not all six live AA combinations were applied')
            report['live_aa_checks']=6
        if appearance_live_check:
            if not live_updated or live_control.word(36)!=2 or live_control.word(40)!=1:raise ValueError('Native live appearance update was not applied')
            report['live_appearance']=dict(applied_revision=2,accepted=True,publication_during_admission=True)
        windows=next((d for d in runtime_exe(exe).parents if d.name=='Windows' and d.parent.name=='package'),None)
        standard=windows==(ROOT/'artifacts/ue-foundation/Shipping/package/Windows').resolve()
        if appearance_profile:
            report.update(diagnostic_receipt(exe))
        elif windows and windows.parent.parent.name=='Shipping':
            report['native_package_receipt']=hashlib.sha256((windows.parent.parent/'build-receipt.json').read_bytes()).hexdigest()
        report['result']='UE_REPLACEMENT_NATIVE_GATE_QUALIFIED' if replacement else 'UE_ADDITIVE_NATIVE_GATE_QUALIFIED'
        report['evidence']=str(output.relative_to(ROOT))
        (output/'qualified.json').write_text(json.dumps(report,indent=2))
        if standard and not disconnect and not lifetimes and not cohort and not resize and not appearance_profile and not damage_check and not break_models:
            target=QUALIFICATION.with_name('replacement-qualification.json') if replacement else QUALIFICATION
            target.write_text(json.dumps(report,indent=2))
        if standard and not appearance_profile and cohort and owners>=6 and not any((break_models,disconnect,lifetimes,resize,cohort_lifetimes,oracle,missing_member,late_member,readiness_probe,admission_probe,native_admission_probe,main_view_baseline,compact_viewer,pipeline_timing,passive_ms,viewport)) and trace_mode=='off' and ue_latency=='default':
            mode='replacement' if replacement else 'additive'
            QUALIFICATION.with_name(f'cohort-{mode}-qualification.json').write_text(json.dumps(report,indent=2))
        print(json.dumps({key:value for key,value in report.items() if key not in ('timing_ms','pipeline_ms','files')},indent=2))
    except Exception as exc:
        if service:
            # Bounded fixture-only metadata: distinguish missing publication from
            # a consumer that cannot see an already-published immutable slot.
            try:
                slots=[]
                for revision in sorted(service.published):
                    base=wire.OFFSET+wire.ASSET_BASE+(revision-1)*wire.ASSET_SLOT
                    guard,ack=struct.unpack('<2I',channel.read(base,8))
                    raw=channel.read(base+8,wire.ASSET.size)
                    fields=wire.ASSET.unpack(raw)
                    from owner_rebind import fnv
                    slots.append(dict(revision=revision,guard=guard,ack=ack,id=fields[0],owner=fields[2],
                        checksum_valid=fnv(raw[:-8])==fields[-1]))
                (output/'catalog-failure.json').write_text(json.dumps(slots,indent=2))
            except Exception:
                pass # Secondary diagnostic failure must not replace the original error.
        (output/'failure.json').write_text(json.dumps(dict(error=str(exc),service=service.summary() if service else None),indent=2));raise
    finally:
        if native is not None and native.poll() is None:native.terminate();native.wait(timeout=5)
        if service:service.stop()
        if live_control:live_control.close()
        receiver.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','scene','consumer','fixture','output'):p.add_argument(name,type=Path)
    p.add_argument('--appearance-profile',type=Path)
    p.add_argument('--live-appearance-check',action='store_true')
    p.add_argument('--comparison-check',action='store_true')
    p.add_argument('--damage-check',action='store_true')
    p.add_argument('--ue-latency',choices=('default','no-lag','gpu-complete'),default='default');p.add_argument('--pipeline-timing',action='store_true');p.add_argument('--passive-ms',type=int,default=0);p.add_argument('--main-view-baseline',action='store_true');p.add_argument('--readiness-probe',action='store_true');p.add_argument('--admission-probe',action='store_true');p.add_argument('--native-admission-probe',action='store_true');p.add_argument('--no-main-view',action='store_true');p.add_argument('--compact-viewer',action='store_true');p.add_argument('--trace',dest='trace_mode',choices=('off','cpu','gpu'),default='off');p.add_argument('--trace-cpu',dest='trace_mode',action='store_const',const='cpu');p.add_argument('--cohort-lifetimes',action='store_true');p.add_argument('--resize',action='store_true');p.add_argument('--viewport',action='store_true');p.add_argument('--unavailable-member',action='store_true');p.add_argument('--oracle',action='store_true');p.add_argument('--late-member',action='store_true');p.add_argument('--secondary-scene',type=Path);p.add_argument('--owners',type=int,default=2);p.add_argument('--missing-member',action='store_true');p.add_argument('--cohort',action='store_true');p.add_argument('--lifetimes',action='store_true');p.add_argument('--replacement',action='store_true');p.add_argument('--disconnect',action='store_true');a=p.parse_args();run(a.exe,a.scene,a.consumer,a.fixture,a.output,replacement=a.replacement,disconnect=a.disconnect,lifetimes=a.lifetimes,cohort=a.cohort,missing_member=a.missing_member,owners=a.owners,secondary_scene=a.secondary_scene,late_member=a.late_member,oracle=a.oracle,resize=a.resize,cohort_lifetimes=a.cohort_lifetimes,trace_mode=a.trace_mode,passive_ms=a.passive_ms,pipeline_timing=a.pipeline_timing,ue_latency=a.ue_latency,compact_viewer=a.compact_viewer,no_main_view=a.no_main_view,readiness_probe=a.readiness_probe,main_view_baseline=a.main_view_baseline,admission_probe=a.admission_probe,native_admission_probe=a.native_admission_probe,viewport=a.viewport,unavailable_member=a.unavailable_member,appearance_profile=a.appearance_profile,appearance_live_check=a.live_appearance_check,comparison_check=a.comparison_check,damage_check=a.damage_check)
