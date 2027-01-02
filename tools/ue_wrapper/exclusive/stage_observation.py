"""Derive a passive recorder under the isolated trial root. Never install or launch."""
import sys

from observation import HERE,ROOT
sys.path.insert(0,str(ROOT/'tools/recon'))
import inspect_pe
from experiment_storage import preflight
from stage_host import once
from stage_present import sha

LAB=ROOT/'artifacts/ue-exclusive'
OUT=LAB/'observer-origins'
PARENT=ROOT/'tools/m1_component/m1_component.cpp'
PARENT_PIN='b7d8a596ed6abc3b07407fa418ecb1cbeb72799ef80f86de2a8884069921b829'
SOURCE=OUT/'observed.cpp'
DLL=OUT/'m1_light_component.dll'
IN_GAME=ROOT/'artifacts/remix-runtime/native-light-tests/m1_light_component.dll'
COMPONENT=OUT/'callback.exe'
FIXTURE=OUT/'samples.exe'
FLEET=OUT/'fleet.exe'
CLIENT='4d65761d7dd69ef1504070261b81e9c200c0af18105033e1c4d2222c62320c29'


def client_proof(path):
    if sha(path)!=CLIENT:
        raise ValueError('The copied SFC client is not the pinned 2.5.6.4 build')
    pe=inspect_pe.inspect(path)
    if pe['machine']!='x86' or pe['image_base']!='0x400000':
        raise ValueError('Unexpected SFC machine or image')
    data=path.read_bytes()
    for rva,entry in ((0x29e300,'53568bf157'),(0x29e3d0,'53568bf157'),(0x2aa4a0,'8bc1568b742408')):
        code=bytes.fromhex(entry)
        offsets=[s['raw_offset']+rva-s['rva'] for s in pe['sections']
                 if 0<=rva-s['rva']<=s['raw_size']-len(code)]
        if len(offsets)!=1 or data[offsets[0]:offsets[0]+len(code)]!=code:
            raise ValueError('Recorded graphics observation points no longer match')
    return pe['sha256']


def observe_fragments(src):
    """Reuse the four existing BRK callbacks only in this passive build.

    SFC_BREAK_SCENE stays disabled. The original live break path retires
    intact owners and creates new live assets. Neither is allowed here.
    """
    begin=src.index('__declspec(noinline) DWORD __cdecl BreakFactoryBody')
    end=src.index('__declspec(naked) DWORD __cdecl HookBreakFactory',begin)
    body=src[begin:end]
    if body.count('g_running&&g_break_requested')!=4:
        raise ValueError('Unexpected break callback set')
    body=body.replace('g_running&&g_break_requested','g_running&&g_outer.observing()')
    body=once(body,'''            // Qualified native transition retires only the intact render instance.
            // The simulation ship and its independently born children are untouched.
            g_live_scene.retire(parent,static_cast<DWORD>(g_frame),static_cast<DWORD>(GetTickCount64()-g_gate_tick));''',
              '            // Passive observation never retires an intact ship.')
    body=once(body,'g_live_scene.breakBorn(result,g_break_factory_scope.parent,visual,index);',
              'g_outer.origins.children.born(result,g_break_factory_scope.parent,visual,index);')
    body=once(body,'g_live_scene.breaks.entries','g_outer.origins.children.entries')
    body=once(body,'''g_live_scene.breakRetire(reinterpret_cast<DWORD>(self),static_cast<DWORD>(g_frame),
            static_cast<DWORD>(GetTickCount64()-g_gate_tick));''',
              'g_outer.origins.retire(reinterpret_cast<DWORD>(self));')
    if 'g_live_scene' in body:
        raise ValueError('Passive break callback writes to live scene')
    src=src[:begin]+body+src[end:]
    skip='if(!g_break_requested&&std::strncmp(hook.name,"break_",6)==0)continue;'
    if src.count(skip)!=2:
        raise ValueError('Changed BRK callback validation/installation')
    return src.replace(skip,skip.replace('!g_break_requested','!g_outer.observing()'))


def derive(src):
    """Use the existing event table, recorder lock, start checks and shutdown guards."""
    src=once(src,'#include "m1_contract.h"','#include "m1_contract.h"\n#include "native_observation.h"')
    src=once(src,'    kEventKindCount = 10,',
             '    kObservedEnd = 10, kObservedView = 11, kEventKindCount = 12,')
    src=once(src,'"polygon_prepare", "ship_destroy"\n',
             '"polygon_prepare", "ship_destroy", "observed_end", "observed_view"\n')
    src=once(src,'extern "C" void HookScene();','''extern "C" void HookScene();
sfc_observe::Trace g_outer;
extern "C" void HookObservedEnd();
extern "C" void HookObservedView();
void* g_observed_end=nullptr;
void* g_observed_view=nullptr;
const BYTE kObservedViewBytes[]={0x8B,0xC1,0x56,0x8B,0x74,0x24,0x08};''')
    src=once(src,'std::array<Hook, 13> g_hooks','std::array<Hook, 15> g_hooks')
    src=once(src,'reinterpret_cast<void*>(&HookBreakRetire)},','''reinterpret_cast<void*>(&HookBreakRetire)},
    {"observed_end",0x0029E3D0,kSceneBytes,sizeof(kSceneBytes),reinterpret_cast<void*>(&HookObservedEnd)},
    {"observed_view",0x002AA4A0,kObservedViewBytes,sizeof(kObservedViewBytes),reinterpret_cast<void*>(&HookObservedView)},''')
    src=once(src,'#undef M1_HOOK_BODY','''extern "C" void __declspec(naked) HookObservedEnd() {
    M1_HOOK_BODY(10,g_observed_end)
}
extern "C" void __declspec(naked) HookObservedView() {
    M1_HOOK_BODY(11,g_observed_view)
}
#undef M1_HOOK_BODY''')
    src=once(src,'g_tramp_break_retire=g_hooks[12].trampoline;',
             '''g_tramp_break_retire=g_hooks[12].trampoline;
    g_observed_end=g_hooks[13].trampoline;
    g_observed_view=g_hooks[14].trampoline;''')
    src=once(src,'    if (module_base != kImageBase) return 2;','''    if (module_base != kImageBase) return 2;
    if (!g_persistent_requested || g_break_requested || g_native_gate_requested ||
        g_native_additive || g_native_cohort_mode || native_insertion::requested() ||
        replacement::requested() || g_config.enable_private_copy || g_config.enable_surface_lighting ||
        g_config.enable_visual_tint || g_config.enable_shading_off || g_config.enable_geometry_hook ||
        !g_config.enable_wrapper_observation || !g_config.enable_mesh_export || !g_outer.open()) return 3;''')
    src=once(src,'    } else if (kind == kScene) {','''    } else if (kind == kObservedEnd) {
        g_outer.seal(thread_id,g_live_scene);
        g_outer.finish(event.ecx,thread_id,event.return_address,safe_copy);
    } else if (kind == kObservedView) {
        g_outer.set_view(event.ecx,thread_id,event.arg1,safe_copy);
    } else if (kind == kScene) {
        // Count scenes before the ship gate arms. Never advance the game clock here.
        g_outer.start(event.ecx,thread_id,event.return_address,g_gate?DWORD(g_frame)+1:0,safe_copy);''')
    at='        record_identity(event,{},reason);'
    src=once(src,at,'        g_outer.boundary(thread_id,valid?0u:sfc_observe::InvalidShip);\n'+at)
    at='        record_identity(event,identity_context,reason);'
    src=once(src,at,'        g_outer.visual(thread_id,event,reason);\n'+at)
    at='        record_identity(event,identity_context,identity_reason);'
    src=once(src,at,'        g_outer.model_evidence(thread_id,event,identity_reason==12,safe_copy);\n'+at)
    at='    } else if (kind == kVisualExit) {'
    src=once(src,at,at+'\n        g_outer.boundary(thread_id);')
    at='            if(g_foreground_notice&&g_replacement&&event.owner_id) {'
    src=once(src,at,'            g_outer.visit(thread_id,event.owner_id,sfc_observe::Visited);\n'+at)
    at='        if(g_insertion_probe&&mainline)'
    src=once(src,at,'''        if(mainline)g_outer.visit(thread_id,event.owner_id,sfc_observe::Model);
        g_outer.model(thread_id,mainline?event.owner_id:0,event.manager,
            event.return_address==kKnownExceptionReturn && model_read && event.model0_vtable==kModel0Vtable
                ? event.model0:0,safe_copy);
'''+at)
    at='        observe_mesh_export(state,event,outcome,safe_copy);'
    src=once(src,at,at+'\n        g_outer.dispatch(thread_id,event,outcome,state,g_live_scene,safe_copy,\n                         {g_break_draw_scope.child,g_break_draw_scope.manager,g_break_draw_scope.epoch,saved[0]});')
    at='            g_live_scene.updatePersistent(event.ecx,static_cast<DWORD>(g_frame),static_cast<DWORD>(GetTickCount64()-g_gate_tick),safe_copy);'
    src=once(src,at,at+'\n        if(outcome==1) g_outer.batch_finished(thread_id);')
    at='        ++g_wrapper_total;++g_wrapper_outcomes[outcome];'
    return once(observe_fragments(src),at,at+'''
        g_outer.polygon(event.ecx,thread_id,(outcome==1||outcome==2)&&state?state->owner_id:0,
                        outcome==1,safe_copy);''')


def source():
    if sha(PARENT)!=PARENT_PIN:
        raise ValueError('Review updated native component before deriving the trial')
    return derive(PARENT.read_text(encoding='utf8'))


def stage():
    from observe_layers import b
    preflight(640*1024**2)
    client_proof(b.TEST/'StarFleetOP.exe')
    OUT.mkdir(parents=True,exist_ok=True)
    if OUT.resolve()!=OUT:
        raise ValueError('Invalid private trial location')
    SOURCE.write_text(source(),encoding='utf8',newline='\n')
    print('Prepared separate native observer source. No install.')


if __name__=='__main__':
    stage()
