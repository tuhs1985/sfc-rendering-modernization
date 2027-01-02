#pragma once
// Restricted to the 64 by 48 synthetic HAL. Never loaded during gameplay.
// Read the exact bound index and vertex ranges via D3D11 staging copies.
// These copies synchronize the GPU, so this is never a timing instrument.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace order_test {
using Microsoft::WRL::ComPtr;
using U=unsigned;
constexpr U Limit=48,MaxStride=128;
struct Batch {
    U frame,count,stride,first,format,strideBase,elementBase;
    INT base;
};
static_assert(sizeof(Batch)==32);
inline void snapshot(ID3D11DeviceContext* ctx,ID3D11Buffer* buffer,UINT64 offset,U bytes,void* dst){
    if(!buffer||!bytes||bytes>Limit*MaxStride)throw 1;
    D3D11_BUFFER_DESC desc{};
    buffer->GetDesc(&desc);
    if(offset>desc.ByteWidth||bytes>desc.ByteWidth-offset)throw 1;
    desc={};
    desc.ByteWidth=bytes;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Device> dev;
    ComPtr<ID3D11Buffer> copy;
    ctx->GetDevice(&dev);
    if(!dev||FAILED(dev->CreateBuffer(&desc,nullptr,&copy)))throw 1;
    D3D11_BOX range{U(offset),0,0,U(offset+bytes),1,1};
    ctx->CopySubresourceRegion(copy.Get(),0,0,0,0,buffer,0,&range);
    D3D11_MAPPED_SUBRESOURCE span{};
    if(FAILED(ctx->Map(copy.Get(),0,D3D11_MAP_READ,0,&span)))throw 1;
    std::memcpy(dst,span.pData,bytes);
    ctx->Unmap(copy.Get(),0);
}
template<class Consume>
inline void visit(ID3D11DeviceContext* ctx,U frame,U count,U first,INT base,Consume consume){
    if(!ctx||!count||count%3||count>Limit)throw 1;
    D3D11_PRIMITIVE_TOPOLOGY topology{};
    ctx->IAGetPrimitiveTopology(&topology);
    if(topology!=D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST)throw 1;
    ComPtr<ID3D11Buffer> vb,ib;
    DXGI_FORMAT fmt{};
    Batch h{frame,count,0,first,0,0,0,base};
    ctx->IAGetVertexBuffers(0,1,&vb,&h.stride,&h.strideBase);
    ctx->IAGetIndexBuffer(&ib,&fmt,&h.elementBase);
    const U width=fmt==DXGI_FORMAT_R16_UINT?2u:fmt==DXGI_FORMAT_R32_UINT?4u:0u;
    if(!vb||!ib||!width||!h.stride||h.stride>MaxStride)throw 1;
    h.format=U(fmt);
    std::array<unsigned char,4*Limit> ix{};
    snapshot(ctx,ib.Get(),h.elementBase+UINT64(first)*width,count*width,ix.data());
    std::array<U,Limit> indices{};
    U lo=~0u,hi=0;
    for(U i=0;i<count;++i){
        U value=0;
        std::memcpy(&value,ix.data()+i*width,width);
        auto ordinal=INT64(value)+base;
        if(ordinal<0||ordinal>0xffffffffll)throw 1;
        indices[i]=U(ordinal);
        lo=std::min(lo,indices[i]);hi=std::max(hi,indices[i]);
    }
    if(hi-lo>=Limit)throw 1;
    std::array<unsigned char,Limit*MaxStride> vertices{};
    snapshot(ctx,vb.Get(),h.strideBase+UINT64(lo)*h.stride,(hi-lo+1)*h.stride,vertices.data());
    consume(h,indices,lo,vertices);
}
struct Order {
    std::FILE* file=nullptr;
    U frame=0,groups=0;
    void begin(){
        if(++frame>90)throw 1;
        if(!file&&fopen_s(&file,"bound.bin","wbx"))throw 1;
    }
    void capture(ID3D11DeviceContext* ctx,U count,U first,INT base){
        if(!file||++groups>540)throw 1;
        visit(ctx,frame,count,first,base,[&](const Batch& h,const auto& indices,U lo,const auto& vertices){
            if(std::fwrite(&h,sizeof(h),1,file)!=1||
               std::fwrite(indices.data(),sizeof(U),count,file)!=count)throw 1;
            for(U i=0;i<count;++i)
                if(std::fwrite(vertices.data()+(indices[i]-lo)*h.stride,h.stride,1,file)!=1)throw 1;
        });
    }
    void close(){
        if(file)std::fclose(file);
        file=nullptr;
    }
};
}
