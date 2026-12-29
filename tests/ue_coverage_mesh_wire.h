// Standalone two-process proof. No live mapping, named SFC resources or changes to the wire.
#pragma once
#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <cstdio>
#include <array>
#include <vector>
#include <string>
#include <stdexcept>
#include <fstream>
#include "game_output_wire.h"
namespace coverage_lab {
using Microsoft::WRL::ComPtr;
inline void need(bool b, const char* message) { if(!b) throw std::runtime_error(message); }
inline void check(HRESULT h) { if(FAILED(h)){printf("HRESULT %08x\n",unsigned(h));throw std::runtime_error("D3D call");} }
struct Transform { float sx,sy,dx,dy,bias,translation[4]; };
struct Scene {
    UINT width,height,vertices,indices,ships;
    std::vector<float> clip;
    std::vector<UINT> faces;
    std::vector<Transform> poses;
    UINT64 mesh,frame;
    void read(std::ifstream& f) {
        f.exceptions(std::ios::badbit|std::ios::failbit);
        auto get=[&](auto* p,size_t count){ f.read(reinterpret_cast<char*>(p),sizeof(*p)*count); };
        get(&width,1);get(&height,1);get(&vertices,1);get(&indices,1);get(&ships,1);
        need(width && height && width<=1920 && height<=1080 && vertices && vertices<100000 &&
             indices && indices%3==0 && indices<=300000 && ships && ships<=6,"bounds");
        clip.resize(vertices*4);faces.resize(indices);poses.resize(ships);
        get(clip.data(),clip.size());get(faces.data(),indices);get(poses.data(),ships);
        for(auto i:faces)need(i<vertices,"vertex index");
        mesh=output_wire::hash(clip.data(),clip.size()*4)^output_wire::hash(faces.data(),indices*4);
        frame=output_wire::hash(poses.data(),poses.size()*sizeof(Transform));
    }
};
struct Device {
    ComPtr<ID3D11Device> d;
    ComPtr<ID3D11DeviceContext> c;
    Device(D3D_FEATURE_LEVEL fl){
        check(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&fl,1,D3D11_SDK_VERSION,&d,nullptr,&c));
    }
    ComPtr<ID3D11Texture2D> texture(UINT w,UINT h,DXGI_FORMAT fmt,UINT samples,UINT bind,UINT misc=0){
        D3D11_TEXTURE2D_DESC t{};
        t.Width=w;t.Height=h;t.MipLevels=t.ArraySize=1;t.Format=fmt;t.SampleDesc.Count=samples;
        t.BindFlags=bind;t.MiscFlags=misc;
        if(!bind){ t.Usage=D3D11_USAGE_STAGING;t.CPUAccessFlags=D3D11_CPU_ACCESS_READ; }
        ComPtr<ID3D11Texture2D> out; check(d->CreateTexture2D(&t,nullptr,&out));return out;
    }
    ComPtr<ID3D11Query> query(D3D11_QUERY kind){
        D3D11_QUERY_DESC q{kind,0};ComPtr<ID3D11Query> out;check(d->CreateQuery(&q,&out));return out;
    }
    template<typename T> T wait(ID3D11Query* q){
        T v{};auto deadline=GetTickCount64()+10000;
        for(;;){
            HRESULT h=c->GetData(q,&v,sizeof(v),0);check(h);if(h==S_OK)return v;
            need(GetTickCount64()<deadline,"GPU timeout");Sleep(1);
        }
    }
};
struct Ticket {
    DWORD session[4];
    UINT64 key;
    DWORD producer;
    UINT generation;
    UINT64 sequence;
};
constexpr DXGI_FORMAT bgra=DXGI_FORMAT_B8G8R8A8_UNORM;
using Views=std::array<ComPtr<ID3D11ShaderResourceView>,3>;
inline bool matches(const game_output::Pool& pool,const Ticket& t,const Scene& s,unsigned index){
    if(index>1 || !t.generation || !game_output::valid(pool.header,t.session,t.producer) ||
       pool.header.receiver_pid!=t.producer || !game_output::valid_layout(pool) ||
       !game_output::native_pixels(pool) || pool.header.error || pool.header.stopped || !pool.header.ready)return false;
    const auto& slot=pool.slots[index];const auto& p=slot.packet;
    DWORD row[8]={0,1,1573,0,0,0,0,4};
    return output_wire::valid(p,t.key,t.producer) && p.width==s.width && p.height==s.height &&
           p.resource_epoch==game_output::slot_epoch(t.generation,index) && p.sequence==t.sequence &&
           p.scene_hash==s.mesh && game_output::matches(p,game_output::metadata(slot),row,t.session,s.frame,601);
}
inline void acquire(game_output::Pool& pool,const Ticket& t,const Scene& scene){
    auto& slot=pool.slots[0];
    need(InterlockedCompareExchange(&slot.state,output_wire::acquired,output_wire::ready)==output_wire::ready,"acquire");
    need(matches(pool,t,scene,0),"active ticket");
    auto wrong=t;
    ++wrong.generation;need(!matches(pool,wrong,scene,0),"resize");
    wrong=t;++wrong.session[0];need(!matches(pool,wrong,scene,0),"session");
    wrong=t;++wrong.sequence;need(!matches(pool,wrong,scene,0),"sequence");
    const auto first=slot.packet;
    auto reject=[&](auto change){
        change(slot.packet);slot.packet.checksum=output_wire::checksum(slot.packet);
        need(!matches(pool,t,scene,0),"stale packet accepted");slot.packet=first;
    };
    reject([](auto& p){++p.owner;});reject([](auto& p){++p.revision;});
    reject([](auto& p){++p.source_frame;});reject([](auto& p){++p.source_state_hash;});
    reject([](auto& p){++p.scene_hash;});reject([](auto& p){++p.width;});
    reject([](auto& p){++p.resource_epoch;});reject([](auto& p){p.handles[0]=0;});
    reject([](auto& p){++p.producer_pid;});
}
inline Views import_triplet(Device& gpu,const game_output::Pool& pool,const Ticket& t,const Scene& scene){
    need(pool.slots[0].state==output_wire::acquired && matches(pool,t,scene,0),"expired acquisition");
    const auto& first=pool.slots[0].packet;
    Views views;
    for(UINT i=0;i<3;++i){
        ComPtr<ID3D11Texture2D> tex;
        check(gpu.d->OpenSharedResource(reinterpret_cast<HANDLE>(uintptr_t(first.handles[i])),IID_PPV_ARGS(&tex)));
        D3D11_TEXTURE2D_DESC desc{};tex->GetDesc(&desc);
        need(desc.Width==scene.width && desc.Height==scene.height && desc.SampleDesc.Count==1 &&
             desc.Format==(i?DXGI_FORMAT_R32_FLOAT:bgra),"incorrect shared texture");
        check(gpu.d->CreateShaderResourceView(tex.Get(),nullptr,&views[i]));
    }
    return views;
}
inline void publish(Scene& s,std::ifstream& f){
    Device gpu(D3D_FEATURE_LEVEL_11_0);
    DWORD pid=GetCurrentProcessId();
    Ticket t{{pid,GetTickCount(),601,1573},GetTickCount64()+pid,pid,7,91};
    auto name=std::wstring(L"Local\\SFCVisibilityLab-")+std::to_wstring(pid)+L"-"+std::to_wstring(t.key);
    HANDLE map=CreateFileMappingW(INVALID_HANDLE_VALUE,nullptr,PAGE_READWRITE,0,sizeof(game_output::Pool),name.c_str());
    need(map && GetLastError()!=ERROR_ALREADY_EXISTS,"private IPC");
    auto* pool=static_cast<game_output::Pool*>(MapViewOfFile(map,FILE_MAP_ALL_ACCESS,0,0,sizeof(game_output::Pool)));
    need(pool!=nullptr,"map view");
    auto& h=pool->header;h.magic=game_output::Magic;h.version=game_output::NativeTargetVersion;h.bytes=sizeof(*pool);
    memcpy(h.session,t.session,16);h.receiver_pid=h.game_pid=h.host_pid=pid;
    pool->reserved[2]=game_output::NativePixelsFlag|game_output::CohortFlag;
    need(game_output::reserve(*pool)==0,"reserve");
    auto& slot=pool->slots[0]; auto& p=slot.packet;
    p.magic_value=output_wire::magic;p.version_value=output_wire::version;p.bytes=sizeof(p);p.producer_pid=pid;
    p.session=t.key;p.resource_epoch=game_output::slot_epoch(t.generation,0);p.sequence=t.sequence;
    p.source_frame=1573;p.owner=1;p.revision=4;p.width=s.width;p.height=s.height;
    p.source_state_hash=s.frame;p.scene_hash=s.mesh;p.published_qpc=1;
    game_output::Metadata meta{};memcpy(meta.source_session,t.session,16);meta.source_sequence=601;
    meta.checksum=game_output::checksum(meta);game_output::metadata(slot,meta);
    std::array<ComPtr<ID3D11Texture2D>,3> textures;
    std::vector<UINT> pixels(s.width*s.height);
    for(UINT i=0;i<3;++i){
        f.read(reinterpret_cast<char*>(pixels.data()),pixels.size()*4);
        auto& tex=textures[i];
        tex=gpu.texture(s.width,s.height,i?DXGI_FORMAT_R32_FLOAT:bgra,1,
            D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE,D3D11_RESOURCE_MISC_SHARED);
        gpu.c->UpdateSubresource(tex.Get(),0,nullptr,pixels.data(),s.width*4,0);
        ComPtr<IDXGIResource> shared;check(tex.As(&shared));HANDLE handle=nullptr;
        check(shared->GetSharedHandle(&handle));p.handles[i]=uintptr_t(handle);
    }
    auto fence=gpu.query(D3D11_QUERY_EVENT);gpu.c->End(fence.Get());gpu.c->Flush();
    need(gpu.wait<BOOL>(fence.Get())!=FALSE,"producer fence");
    p.checksum=output_wire::checksum(p);
    InterlockedExchange(&h.ready,1);InterlockedExchange(&slot.state,output_wire::ready);
    wchar_t path[MAX_PATH];need(GetModuleFileNameW(nullptr,path,MAX_PATH)<MAX_PATH,"exe path");
    auto cmd=std::wstring(L"\"")+path+L"\" "+name+L" "+std::to_wstring(pid)+L" "+
             std::to_wstring(t.session[1])+L" "+std::to_wstring(t.key);
    STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION pi{};
    need(CreateProcessW(path,cmd.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,nullptr,&si,&pi)!=0,"child");
    CloseHandle(pi.hThread);
    const auto status=WaitForSingleObject(pi.hProcess,60000);
    DWORD code=1;GetExitCodeProcess(pi.hProcess,&code);CloseHandle(pi.hProcess);
    std::ifstream report("child.log");std::string line;while(std::getline(report,line))puts(line.c_str());
    need(status==WAIT_OBJECT_0 && code==0 && slot.state==output_wire::acknowledged,"consumer failed");
    need(output_wire::valid_ack(slot,p),"consumer acknowledged the wrong packet");
    auto stale=p;
    ++stale.sequence;need(!output_wire::valid_ack(slot,stale),"stale ACK sequence");
    stale=p;++stale.resource_epoch;need(!output_wire::valid_ack(slot,stale),"stale ACK epoch");
    stale=p;++stale.session;need(!output_wire::valid_ack(slot,stale),"stale ACK session");
    UnmapViewOfFile(pool);CloseHandle(map);
}
} // namespace coverage_lab
