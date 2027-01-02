"""Derive the OP 2.5.6.4 passive contact diagnostic in a private build folder.

The existing M1 component owns the hook table, recorder lock, lifecycle and
restoration. Only the known client and the fixed graphics sites below qualify.
Never stage into the game or change the existing live or diagnostic DLLs.
"""
import argparse
import contact_origins
import hardware_operations as hal
from pathlib import Path

import stage_source_callback as callback
import stage_observation as scene
import stage_source as graphics
from stage_source import LAB, ROOT, HERE, sha, once, demand, preflight
from observe_layers import b

OUT=LAB/'contact-004'
DLL=OUT/'m1_light_component.dll'
SOURCE=OUT/'observed.cpp'
FIXTURE=OUT/'contact.exe'
ADDON=graphics.ADDON
EXE=graphics.EXE

# Names, VA, complete instruction spans and the number of original stack
# arguments for thiscall. These are OP's own graphics calls, never an SDK
# detour. "api" means a local indirect call or gate with a paired observation.
# The five original entry sites retain their M1 verification bytes.
METHODS=(('Scene','Scene','g_tramp_scene',0,0),
         ('ObservedEnd','SceneEnd','g_observed_end',0,10),
         ('Wrapper','List','g_tramp_wrapper',3,7),
         ('Prepare','Select','g_tramp_prepare',4,None),
         ('Geometry','Fan','g_tramp_geometry',4,None))
SITES=(
    ('Line',0x6ab830,'83ec505357',1),
    ('Points',0x6aba70,'83ec24538bd9',2),
    ('BeginPrimitive',0x6ac7c0,'8b44240433d2',1),
    ('EndPrimitive',0x6ac810,'568bf16a01',0),
    ('FlushPrimitive',0x6ac900,'515355568bf1',1),
    ('Bind',0x6a8860,'568bf18b86fc3b0000',2),
    ('Allocate',0x6a8930,'558bec6aff',5),
    ('Upload',0x6a8e50,'6aff687bae7800',4),
    ('LogicalRelease',0x40efcb,'8b54240456',1),
    ('DoneTextures',0x6a87a0,'5153558be9',0),
    ('Lock',0x6a6f40,'83ec7c568bf1',0),
    ('Unlock',0x6a6fe0,'568bf1578b4660',0),
    ('Restore',0x6a7060,'8b415885c0',0),
    ('Rebind',0x6a7760,'81ec04040000',3),
    ('Blit',0x6a7370,'83ec385355',4),
    ('Transparent',0x6a7530,'81eca0000000',5),
    ('Sprite',0x6a69a0,'83ec105355',8),
    ('PreCursor',0x6a34b0,'83ec105355',1),
    ('PostCursor',0x6a35c0,'8a410c84c0',1),
    ('Flip',0x69eb90,'568bf18a86283c0000',0),
    ('Show',0x6a84b0,'8b41305685c0',0),
    ('Recover',0x6a8540,'568bf18b4630',0),
    ('Release',0x69f1d0,'568bf18b4e10',0),
    ('Ink555',0x538621,'558bec83ec0c','ink'),
    ('Ink565',0x538897,'558bec83ec0c','ink'),
    ('BatchTri',0x6ab3bd,'6a0450ff5274','api'),
    ('BatchPoint',0x6ab3d6,'6a0150ff5270','api'),
    ('LineTri',0x6ab8b5,'6a0450ff5574','api'),
    ('LinePoint',0x6ab8c8,'6a0150ff5270','api'),
    ('LineSelf',0x6aba57,'6a0257ff5170','api'),
    ('PointTri',0x6abb3d,'6a0450ff5674','api'),
    ('PointPoint',0x6abb50,'6a0150ff5170','api'),
    ('FullTri',0x6abd5c,'6a0450ff5774','api'),
    ('FullPoint',0x6abd6f,'6a0150ff5270','api'),
    ('BindNull',0x6a889c,'ff9198000000','api'),
    ('BindTexture',0x6a88e1,'ff9298000000','api'),
    ('DeviceStart',0x69e367,'508b08ff5124','api'),
    ('DeviceEnd',0x69e418,'508b08ff5128','api'),
    ('AppFirst',0x4012e8,'ff12807e1400','api'),
    ('AppLast',0x401302,'ff5008807e1400','api'),
    ('DisplayGate',0x401313,'803da230890000','api'),
    ('PreScene',0x69e356,'ff96dc1e0000','api'),
    ('PostScene',0x69e480,'ff96e41e0000','api'),
    ('SourceLock',0x6a90cf,'8bcdff521c','api'),
    ('SourceCopy',0x6a919b,'508bceff574c','api'),
    ('FlipFull',0x6a84d9,'6a0050ff522c','api'),
    ('FlipWindow',0x6a84f2,'525150ff5614','api'),
    ('GuardIn',0x40b370,'8b01ff501c','api'),
    ('GuardOut',0x40b3b5,'8b01ff5020','api'),
    ('DrawUI',0x40b366,'56578bf98b0d248c8900','entry'),
    ('FramePost',0x40132b,'8b068bceff5014','api'),
    ('SpriteEmpty',0x6a6ae4,'32c05f5e5d','entry'),
)


def check_client():
    path=b.TEST/'StarFleetOP.exe'
    scene.client_proof(path)
    pe=scene.inspect_pe.inspect(path)
    image=path.read_bytes()
    contact_origins.verify(pe,image)
    limit=0
    for name,va,signature,kind in sorted(SITES,key=lambda item:item[1]):
        body=bytes.fromhex(signature)
        demand(va>=limit and 5<=len(body)<=10,'Unexpected OP site '+name)
        limit=va+len(body)
        rva=va-0x400000
        cuts=[s['raw_offset']+rva-s['rva'] for s in pe['sections']
              if 0<=rva-s['rva']<=s['raw_size']-len(body)]
        demand(len(cuts)==1 and image[cuts[0]:cuts[0]+len(body)]==body,'Changed OP site '+name)
    return pe['sha256']


def method(label,kind,original,n,record):
    # Keep OP's actual caller and argument words for the old entry recorder.
    # The original member receives a duplicate argument list. The only bytes
    # popped here belong to that member. Plain integers throughout, including
    # low-byte status results. No synthetic return address on OP's stack.
    args=','.join(['unsigned']*(n+1))
    values=''.join(f',stack[{i+1}]' for i in range(n))
    before='    __asm { lock inc dword ptr [g_in_hook_spans] }' if record is None else f'    CONTACT_ORIGINAL({record})'
    return f'''__declspec(noinline) unsigned __cdecl ContactBody{label}(unsigned self,const unsigned* stack){{
    BreakHookError saved;
    const sfc_contact::Call c{{sfc_contact::{kind},self,reinterpret_cast<unsigned>(stack),stack[0],stack+1}};
    auto w=g_running?g_contact.before(c):sfc_contact::Window{{}};
    using Member=unsigned (__thiscall*)({args});
    saved.before();
    const auto result=reinterpret_cast<Member>({original})(self{values});
    saved.after();
    g_contact.after(c,w,result);
    return result;
}}
extern "C" void __declspec(naked) Hook{label}(){{
{before}
    __asm {{ push esp }}
    __asm {{ push ecx }}
    __asm {{ call ContactBody{label} }}
    __asm {{ add esp,8 }}
    __asm {{ lock dec dword ptr [g_in_hook_spans] }}
    __asm {{ ret {n*4} }}
}}'''


def assembly_macros(src):
    # Reuse M1's preservation of the caller's complete integer and FPU state.
    start=src.index('#define M1_HOOK_BODY(')
    end=src.index('\n\n',start)
    block=src[start:end]
    original=once(block,'M1_HOOK_BODY(kind_value, trampoline_name)','CONTACT_ORIGINAL(kind_value)')
    original=once(original,'    __asm { lock dec dword ptr [g_in_hook_spans] } \\\n','')
    original=original[:original.rindex('    __asm { popfd }')]+'    __asm { popfd }'
    middle=block[block.index('    __asm { call RecordHook }'):block.index('    __asm { mov eax, esp }',block.index('    __asm { call CoordinateAfterCapture }'))]
    guard=once(block,middle,'    __asm { call receiver } \\\n    __asm { add esp, 8 } \\\n')
    guard=once(guard,'M1_HOOK_BODY(kind_value, trampoline_name)','CONTACT_ENTRY(kind_value,receiver,trampoline_name)')
    pre=once(guard,'CONTACT_ENTRY','CONTACT_BEFORE')
    pre=once(pre,'    __asm { lock dec dword ptr [g_in_hook_spans] } \\\n','')
    post=once(guard,'CONTACT_ENTRY','CONTACT_AFTER')
    post=once(post,'    __asm { lock inc dword ptr [g_in_hook_spans] } \\\n','')
    return '\n'.join([original,guard,pre,post])


def contact_headers():
    parts=callback.sources()
    native=parts['native_observation.h']
    at='#include "source_link.h"'
    native=once(native,at,at+'''
#include "world_presence.h"
#include "contact_native.h"
namespace {
bool safe_copy(DWORD,void*,DWORD);
sfc_contact::Channel g_contact_channel;
sfc_contact::Trace<sfc_contact::Channel,decltype(&safe_copy)> g_contact(g_contact_channel,safe_copy);
}''')
    at='        capture(m,row.begin,read);'
    native=once(native,at,at+'\n        g_contact.sceneStart(m,row.seq,row.frame,row.faults);')
    at='                         d.kind==Unknown?fragment.model:state?state->model0:0,sample,read);'
    native=once(native,at,at+'''
        const auto currentContact=bindings.take();
        const bool cue=g_contact_channel.effects()&&!currentContact&&d.kind==Main&&state&&
            sfc_contact::local_primary(d,scope,row.faults,row.seq,row.wrappers,manager,e,state->model0,read);
        g_contact.link(d,e.return_address,currentContact,cue);''')
    return native,parts['observed.cpp']


def component(src):
    demand(src==scene.source(),'Unexpected M1 parent')
    # g_contact is additional to the original camera/owner channel.
    src=once(src,'|| !g_outer.open()) return 3;','|| !g_outer.open() || !g_contact.open()) return 3;')
    src=once(src,'        DeleteCriticalSection(&g_lock);','        g_contact.close();\n        DeleteCriticalSection(&g_lock);')
    src=once(src,'    BYTE original[8]{};','    BYTE original[10]{};')
    src=once(src,'    BYTE patch[8]{};','    BYTE patch[10]{};')
    for old in ('        if(!g_config.enable_private_copy && std::strcmp(hook.name,"polygon_prepare")==0) continue;',
                '        if (!g_config.enable_geometry_hook &&\n            std::strcmp(hook.name, "geometry_submit") == 0) continue;'):
        demand(src.count(old)==2,'Check the two original admission loops')
        # Only the contacts below. Never call the preparation or geometry
        # substitution callbacks and never enable either substitution mode.
        src=src.replace(old,'        // Private read-only OP contact. No substitution modes.')
    definitions=[assembly_macros(src),'#include "contact_sites.h"']
    declarations=[]
    hooks=[]
    assign=[]
    returns=[]
    for label,kind,ptr,n,record in METHODS:
        start=src.index(f'extern "C" void __declspec(naked) Hook{label}()')
        end=src.index('\n}',start)+2
        original=src[start:end]
        demand('M1_HOOK_BODY(' in original and len(original)<155,'Check entry '+label)
        src=once(src,original,'// Paired OP callback below.')
        definitions.append(method(label,kind,ptr,n,record))
    for i,(name,va,signature,kind) in enumerate(SITES,15):
        label='Contact'+name
        ptr='g_contact_'+name
        data=','.join(f'0x{x:02x}' for x in bytes.fromhex(signature))
        declarations.extend([f'extern "C" void Hook{label}();',f'void* {ptr}=nullptr;',
                             f'const BYTE k{label}Bytes[]={{{data}}};'])
        hooks.append(f'    {{"contact_{name}",0x{va-0x400000:x},k{label}Bytes,sizeof(k{label}Bytes),reinterpret_cast<void*>(&Hook{label})}},')
        assign.append(f'    {ptr}=g_hooks[{i}].trampoline;')
        if isinstance(kind,int):
            definitions.append(method(label,name,ptr,kind,None))
        elif kind=='api':
            # OP's indirect call executes as-is. Route its normal continuation
            # through a post-call observer without writing a single return value.
            # The original gate compares are observed through their saved flags.
            declarations.extend([f'extern "C" void After{label}();',f'void* {ptr}Return=nullptr;'])
            returns.append(f'    if(&hook==&g_hooks[{i}]){{ {ptr}Return=next;next=reinterpret_cast<BYTE*>(&After{label}); }}')
            definitions.append(f'''extern "C" void __declspec(naked) Hook{label}(){{
    CONTACT_BEFORE({i},ContactBefore,{ptr})
}}
extern "C" void __declspec(naked) After{label}(){{
    CONTACT_AFTER({i},ContactAfter,{ptr}Return)
}}''')
        else:
            definitions.append(f'''extern "C" void __declspec(naked) Hook{label}(){{
    CONTACT_ENTRY({i},ContactBefore,{ptr})
}}''')
    at='std::array<Hook, 15> g_hooks'
    src=once(src,at,'\n'.join(declarations)+f'\nstd::array<Hook, {15+len(SITES)}> g_hooks')
    at='    {"observed_view",0x002AA4A0,kObservedViewBytes,sizeof(kObservedViewBytes),reinterpret_cast<void*>(&HookObservedView)},'
    src=once(src,at,at+'\n'+'\n'.join(hooks))
    at='    g_observed_view=g_hooks[14].trampoline;'
    src=once(src,at,at+'\n'+'\n'.join(assign))
    src=once(src,'#undef M1_HOOK_BODY','\n'.join(definitions)+'\n#undef M1_HOOK_BODY')
    src=once(src,'    const std::intptr_t back = reinterpret_cast<BYTE*>(target + hook.length) -',
             '    BYTE* next=target+hook.length;\n'+'\n'.join(returns)+'\n    const std::intptr_t back = next -')
    return src


def sources():
    native,src=contact_headers()
    names=',\n'.join(f'    sfc_contact::{name}'+('+64' if kind=='ink' else '') for name,_,_,kind in SITES)
    table=f'constexpr unsigned ContactNames[]={{{names}}};\n'
    fixture=(ROOT/'tests/exclusive_component.cpp').read_text('utf8')
    fixture=once(fixture,'#include "observed.cpp"','#include "observed.cpp"\n#include "exclusive_contact.h"')
    fixture=once(fixture,'int main(int argc,char** argv)', 'int contact_main(int argc,char** argv)')
    fixture=once(fixture,'    g_running=1;','    contact_fixture::start(manager.data());\n    g_running=1;')
    fixture=once(fixture,'        RecordHook(kind,saved);',
                 '        RecordHook(kind,saved);\n        contact_fixture::call(kind,m,args);')
    fixture=once(fixture,'        RecordHook(kWrapper,saved);',
                 '        RecordHook(kWrapper,saved);\n        contact_fixture::call(kWrapper,manager,args);')
    fixture=once(fixture,'    g_running=0;','    contact_fixture::finish();\n    g_running=0;')
    setup=hal.includes()['hal_setup.inc']
    setup=once(setup,'    auto dxgi=LoadLibraryW(L".\\\\dxgi.dll");\n','')
    setup=once(setup,'if(!direct||!dxgi)','if(!direct)')
    setup=once(setup,'    auto module=GetModuleHandleW(L"Split.addon32");\n','')
    return {'contact_direct.h':contact_origins.header(),'native_observation.h':native,'contact_names.h':table,'observed.cpp':component(src),
            'fixture.cpp':fixture,'contact_setup.inc':setup}


def prepare():
    check_client()
    graphics.verify_source()
    preflight(12*1024**2)
    demand(OUT.resolve()==OUT,'Unexpected contact path')
    OUT.mkdir(exist_ok=True,parents=True)
    for name,data in sources().items():
        p=OUT/name
        demand(p.resolve()==p and (not p.exists() or p.stat().st_nlink==1),'Linked diagnostic source')
        p.write_text(data,encoding='utf8',newline='\n')
    print('Staged passive OP observer sources. Game and qualified builds unchanged.')


if __name__=='__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    prepare()
