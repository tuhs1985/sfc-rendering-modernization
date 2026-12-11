#include "../src/rendering/ue/ue_output_normalizer.h"
#include <cstdio>
#include <vector>
using Microsoft::WRL::ComPtr;
void need(bool v,const char* why){if(!v)throw std::runtime_error(why);}
void hr(HRESULT v){need(SUCCEEDED(v),"GPU fixture operation");}
int main(){try{
    ComPtr<ID3D11Device> d;ComPtr<ID3D11DeviceContext> c;
    hr(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&d,nullptr,&c));
    sfc_ue_output::Normalizer normalizer(d.Get());
    const uint32_t colour[8]{0xff000000,0xff112233,0xff445566,0xff778899,0xffabcdef,0xff123456,0xff334455,0xff667788};
    const float depth[8]{10,10,10,10,10,0,10,10};
    const float index[8]{0,1,255,2,1.5f,0,-1,256};
    auto make=[&](DXGI_FORMAT format,const void* bytes,UINT flags){ComPtr<ID3D11Texture2D> out;
        D3D11_TEXTURE2D_DESC desc{};desc.Width=8;desc.Height=1;desc.MipLevels=desc.ArraySize=desc.SampleDesc.Count=1;desc.Format=format;desc.BindFlags=flags;
        D3D11_SUBRESOURCE_DATA source{bytes,32,0};hr(d->CreateTexture2D(&desc,bytes?&source:nullptr,&out));return out;};
    auto a=make(DXGI_FORMAT_B8G8R8A8_UNORM,colour,D3D11_BIND_SHADER_RESOURCE);
    auto b=make(DXGI_FORMAT_R32_FLOAT,depth,D3D11_BIND_SHADER_RESOURCE);
    auto mask=make(DXGI_FORMAT_R32_FLOAT,index,D3D11_BIND_SHADER_RESOURCE);
    ComPtr<ID3D11Texture2D> images[3];ID3D11Texture2D* raw[3]{};
    for(unsigned n=0;n<3;++n){images[n]=make(n?DXGI_FORMAT_R32_FLOAT:DXGI_FORMAT_B8G8R8A8_UNORM,nullptr,D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET);raw[n]=images[n].Get();}
    const auto input=normalizer.bind_inputs(a.Get(),b.Get(),mask.Get());const auto target=normalizer.bind_targets(raw);
    sfc_ue_export::OwnerTable owners{};owners.count=256;owners.ids[0]=65537;owners.ids[1]=70001;owners.ids[255]=0x80000007u;
    normalizer.draw(c.Get(),input,target,0,0,-1,-2,3,&owners);
    D3D11_TEXTURE2D_DESC desc{};images[2]->GetDesc(&desc);desc.BindFlags=0;desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    ComPtr<ID3D11Texture2D> read;hr(d->CreateTexture2D(&desc,nullptr,&read));c->CopyResource(read.Get(),images[2].Get());c->Flush();
    D3D11_MAPPED_SUBRESOURCE map{};hr(c->Map(read.Get(),0,D3D11_MAP_READ,0,&map));
    const uint32_t expected[8]{65537,70001,0x80000007u,0,0,0,0,0};
    const bool same=std::memcmp(map.pData,expected,sizeof(expected))==0;c->Unmap(read.Get(),0);need(same,"Exact full owner IDs / omitted / index0 background ownership failed");
    bool rejected=false;try{normalizer.draw(c.Get(),input,target,0,0,-1,-2,3);}catch(const std::runtime_error&){rejected=true;}
    need(rejected,"Owner index input silently used player-only constant");
    std::puts("PASS actual GPU owner lookup: 256 rows, full32-bit epochs, omitted/invalid indices and depth-qualified index0");return 0;
}catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
