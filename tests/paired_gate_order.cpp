// Extra observer for the hidden gatepair.exe test only. The blocking reads
// perturb submission timing, so the primary timings must use the original lab.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11.h>
#include <wrl/client.h>
#include <reshade.hpp>
#include <bit>
#include <array>
#include <vector>
#include <cstring>
#include <cstdio>
#include <algorithm>
#include <cstdint>

namespace {
using Microsoft::WRL::ComPtr;
using U=unsigned;
using u64=std::uint64_t;
struct Vertex { float x,y,z,rhw; U colour,spec;float u,v; };
static_assert(sizeof(Vertex)==32);
using Stream=std::vector<Vertex>;
struct Image {
    Stream data;
    std::vector<U> cuts;
};
Image reference[2],current;
U frame=0,part=0;
bool bad=false;
constexpr U cap=131072;

// The first member of the stable local Trial test interface is its mode.
// Never query or attach to a game or any other renderer.
struct Trial;
const U* mode=nullptr;
bool attach(){
    const auto parent=GetModuleHandleW(L"GatePair.addon32");
    if(!parent)return false;
    const auto open=std::bit_cast<Trial*(*)()>(GetProcAddress(parent,"OpenPair"));
    if(!open)return false;
    mode=reinterpret_cast<const U*>(open());
    return mode!=nullptr;
}

bool read(ID3D11DeviceContext* ctx,ID3D11Buffer* buffer,u64 start,U n,void* bytes){
    D3D11_BUFFER_DESC desc{};buffer->GetDesc(&desc);
    if(!n||start>desc.ByteWidth||n>desc.ByteWidth-start)return false;
    ComPtr<ID3D11Device> d;ctx->GetDevice(&d);
    desc={};desc.ByteWidth=n;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Buffer> staging;
    if(FAILED(d->CreateBuffer(&desc,nullptr,&staging)))return false;
    D3D11_BOX region{U(start),0,0,U(start+n),1,1};
    ctx->CopySubresourceRegion(staging.Get(),0,0,0,0,buffer,0,&region);
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if(FAILED(ctx->Map(staging.Get(),0,D3D11_MAP_READ,0,&mapped)))return false;
    std::memcpy(bytes,mapped.pData,n);ctx->Unmap(staging.Get(),0);
    return true;
}
bool report(U m){
    // Distinct final marker and independent scene starts bracket each stream.
    if(part==0)++frame;
    constexpr U expected[]={0,1,7,15,16,16};
    if(frame>48||m!=expected[part])return false;
    const U side=part%2;
    if(part<2)reference[side]=current;
    const auto& base=reference[side];
    if(current.data.size()!=base.data.size())return false;
    U diff[8]{},errors=0;
    for(size_t k=0;k<base.data.size();++k){
        const auto a=std::bit_cast<std::array<U,8>>(base.data[k]);
        const auto b=std::bit_cast<std::array<U,8>>(current.data[k]);
        errors+=a!=b;
        for(U j=0;j<8;++j)diff[j]+=a[j]!=b[j];
    }
    FILE* out=nullptr;
    if(fopen_s(&out,"ordered.txt",frame==1&&!part?"wx":"a")||!out)return false;
    std::fprintf(out,"%u %u %zu %u %u",frame,part,current.data.size(),errors,U(base.cuts==current.cuts));
    for(auto n:diff)std::fprintf(out," %u",n);
    for(auto n:current.cuts)std::fprintf(out," %u",n);
    std::fprintf(out,"\n");
    if(std::fclose(out)!=0)return false;
    current.data.clear();current.cuts.clear();part=(part+1)%6;return true;
}
bool observe(ID3D11DeviceContext* ctx,U n,U start,INT base){
    if(!mode&&!attach())return false;
    const U m=*mode;
    if(m!=0&&m!=1&&m!=7&&m!=15&&m!=16)return true;
    U stride=0,vo=0,io=0;
    DXGI_FORMAT fmt{};
    ComPtr<ID3D11Buffer> vb,ib;
    ctx->IAGetVertexBuffers(0,1,&vb,&stride,&vo);
    ctx->IAGetIndexBuffer(&ib,&fmt,&io);
    D3D11_PRIMITIVE_TOPOLOGY topology{};ctx->IAGetPrimitiveTopology(&topology);
    const U width=fmt==DXGI_FORMAT_R16_UINT?2:fmt==DXGI_FORMAT_R32_UINT?4:0;
    if(!width||!vb||!ib||stride!=32||!n||n%3||n>cap-current.data.size()||
       topology!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)return false;
    std::vector<BYTE> raw(n*width);
    if(!read(ctx,ib.Get(),io+u64(start)*width,n*width,raw.data()))return false;
    std::vector<U> ids(n);
    for(U j=0;j<n;++j)std::memcpy(&ids[j],raw.data()+width*j,width);
    const auto mm=std::minmax_element(ids.begin(),ids.end());
    const auto low=std::int64_t(*mm.first)+base;
    const U distance=*mm.second-*mm.first;
    if(low<0||distance>=cap)return false;
    Stream vertices(distance+1);
    if(!read(ctx,vb.Get(),vo+u64(low)*stride,(distance+1)*stride,vertices.data()))return false;
    for(auto id:ids)current.data.push_back(vertices[id-*mm.first]);
    current.cuts.push_back(n);
    if(current.data.front().x!=32||current.data.front().y!=60)return false;
    const auto& end=current.data.back();
    return !(end.x==1015&&end.y==511&&end.z==.01f)||report(m);
}
bool draw(reshade::api::command_list* cmd,U n,U instances,U start,INT base,U first){
    if(bad)return false;
    try{
        if(instances!=1||first||cmd->get_device()->get_api()!=reshade::api::device_api::d3d11||
           !observe(reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native())),n,start,base))
            bad=true;
    }catch(...){bad=true;}
    return false;
}
}
BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        wchar_t path[MAX_PATH]{};
        const DWORD n=GetModuleFileNameW(nullptr,path,MAX_PATH);
        if(!n||n>=MAX_PATH||!wcsrchr(path,L'\\')||_wcsicmp(wcsrchr(path,L'\\')+1,L"gatepair.exe")||
            !GetEnvironmentVariableW(L"SFC_OFFLINE_GATE_ORDER",nullptr,0)||!reshade::register_addon(m))return FALSE;
        reshade::register_event<reshade::addon_event::draw_indexed>(draw);
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::draw_indexed>(draw);
        reshade::unregister_addon(m);
    }
    return TRUE;
}
