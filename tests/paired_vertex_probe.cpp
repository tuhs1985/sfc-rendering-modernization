// Hidden fixture executables only. Synchronous readback deliberately excluded from gameplay.
// The application and the original split observer are the previously verified binaries.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11.h>
#include <wrl/client.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <reshade.hpp>

namespace {
using Microsoft::WRL::ComPtr;
using u64=std::uint64_t;
using api=reshade::api::command_list;
#ifdef SFC_SHIP_VERTEX_LAB
constexpr UINT Limit=32768, MaxStride=32, Width=1920, Height=1080;
constexpr auto Client=L"ships.exe";
#else
constexpr UINT Limit=12, MaxStride=128, Width=64, Height=48;
constexpr auto Client=L"translated.exe";
#endif
UINT records=0,vertices=0;
BYTE indices[Limit*4],points[Limit*MaxStride],packet[9*sizeof(UINT)+Limit*MaxStride];
UINT idx[Limit];
bool failed=false;

// Read exactly the bounded subrange consumed by this indexed draw, before reuse.
bool read(ID3D11DeviceContext* c,ID3D11Buffer* src,u64 begin,UINT bytes,void* out){
    D3D11_BUFFER_DESC desc{};
    src->GetDesc(&desc);
    if(!bytes||begin>desc.ByteWidth||bytes>desc.ByteWidth-begin)return false;
    ComPtr<ID3D11Device> dev;
    c->GetDevice(&dev);
    desc={};
    desc.ByteWidth=bytes;
    desc.Usage=D3D11_USAGE_STAGING;
    desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Buffer> copy;
    if(FAILED(dev->CreateBuffer(&desc,nullptr,&copy)))return false;
    D3D11_BOX box{UINT(begin),0,0,UINT(begin+bytes),1,1};
    c->CopySubresourceRegion(copy.Get(),0,0,0,0,src,0,&box);
    D3D11_MAPPED_SUBRESOURCE map{};
    if(FAILED(c->Map(copy.Get(),0,D3D11_MAP_READ,0,&map)))return false;
    std::memcpy(out,map.pData,bytes);
    c->Unmap(copy.Get(),0);
    return true;
}

bool capture(ID3D11DeviceContext* c,UINT n,UINT start,INT base){
    D3D11_PRIMITIVE_TOPOLOGY topology{};
    c->IAGetPrimitiveTopology(&topology);
    ComPtr<ID3D11Buffer> vb,ib;
    UINT stride=0,vo=0,io=0;
    DXGI_FORMAT format{};
    c->IAGetIndexBuffer(&ib,&format,&io);
    c->IAGetVertexBuffers(0,1,&vb,&stride,&vo);
    const UINT width=format==DXGI_FORMAT_R16_UINT?2:format==DXGI_FORMAT_R32_UINT?4:0;
    if(!ib||!vb||!width||!stride||stride>MaxStride||topology!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST||
       !n||n%3||n>Limit||++records>324*6||n>131072-vertices)return false;
    vertices+=n;
    if(!read(c,ib.Get(),io+u64(start)*width,width*n,indices))return false;
    for(UINT j=0;j<n;++j){
        idx[j]=0;
        std::memcpy(idx+j,indices+j*width,width);
    }
    const auto range=std::minmax_element(idx,idx+n);
    const auto low=std::int64_t(*range.first)+base;
    const UINT distance=*range.second-*range.first;
    if(low<0||distance>=Limit)return false;
    if(!read(c,vb.Get(),vo+u64(low)*stride,(distance+1)*stride,points))return false;
    UINT header[]={records,n,stride,width,vo,io,start,UINT(base),*range.first};
    static_assert(sizeof(header)==9*sizeof(UINT));
    std::memcpy(packet,header,sizeof(header));
    for(UINT j=0;j<n;++j)std::memcpy(packet+sizeof(header)+j*stride,points+(idx[j]-*range.first)*stride,stride);
    HANDLE file=CreateFileW(L"vertices.bin",FILE_APPEND_DATA,0,nullptr,records==1?CREATE_NEW:OPEN_EXISTING,
                            FILE_ATTRIBUTE_NORMAL,nullptr);
    if(file==INVALID_HANDLE_VALUE)return false;
    const DWORD len=DWORD(sizeof(header))+n*stride;
    DWORD written=0;
    const bool ok=WriteFile(file,packet,len,&written,nullptr)&&written==len;
    CloseHandle(file);
    return ok;
}

bool indexed(api* cmd,UINT n,UINT instances,UINT start,int base,UINT firstInstance){
    if(failed||cmd->get_device()->get_api()!=reshade::api::device_api::d3d11)return false;
    auto* ctx=reinterpret_cast<ID3D11DeviceContext*>(uintptr_t(cmd->get_native()));
    ComPtr<ID3D11DepthStencilView> depth;
    ctx->OMGetRenderTargets(0,nullptr,&depth);
    if(!depth)return false;
    ComPtr<ID3D11Resource> target;
    ComPtr<ID3D11Texture2D> surface;
    depth->GetResource(&target);
    if(FAILED(target.As(&surface)))return false;
    D3D11_TEXTURE2D_DESC desc{};
    surface->GetDesc(&desc);
    if(desc.Width==Width&&desc.Height==Height&&desc.SampleDesc.Count==8){
        if(instances!=1||firstInstance||!capture(ctx,n,start,base))failed=true;
    }
    return false;
}
}

#ifdef SFC_SHIP_VERTEX_LAB
// The fixture reads the cumulative boundary after completing each offscreen scene.
extern "C" __declspec(dllexport) UINT VertexCount(){return failed?UINT_MAX:records;}
#endif

BOOL APIENTRY DllMain(HMODULE m,DWORD reason,LPVOID){
    if(reason==DLL_PROCESS_ATTACH){
        wchar_t path[MAX_PATH]{};
        const DWORD n=GetModuleFileNameW(nullptr,path,MAX_PATH);
        if(!n||n>=MAX_PATH||!wcsrchr(path,L'\\')||_wcsicmp(wcsrchr(path,L'\\')+1,Client)||
           !GetEnvironmentVariableW(L"SFC_VERTEX_LAB",nullptr,0)||!reshade::register_addon(m))return FALSE;
        reshade::register_event<reshade::addon_event::draw_indexed>(indexed);
    }else if(reason==DLL_PROCESS_DETACH){
        reshade::unregister_event<reshade::addon_event::draw_indexed>(indexed);
        reshade::unregister_addon(m);
    }
    return TRUE;
}
