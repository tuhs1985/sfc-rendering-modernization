// Offline only. Build with the temporary, mask-selectable compositor generated
// by probe_fractional_coverage.py. No SFC installation or live IPC.
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <fstream>
#include <vector>
#include <stdexcept>
#include "coverage_compositor.h"

using Microsoft::WRL::ComPtr;
constexpr UINT W=512,H=288;
static void require(bool b){if(!b)throw std::runtime_error("coverage fixture failed");}
static void check(HRESULT h){require(SUCCEEDED(h));}

static void run(D3D_FEATURE_LEVEL level,const char* path){
    ComPtr<ID3D11Device> d;
    ComPtr<ID3D11DeviceContext> c;
    check(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,
                            D3D11_SDK_VERSION,&d,nullptr,&c));
    auto texture=[&](DXGI_FORMAT format,UINT samples,UINT bind,const void* pixels=nullptr){
        D3D11_TEXTURE2D_DESC desc{};
        desc.Width=W;desc.Height=H;desc.MipLevels=desc.ArraySize=1;
        desc.Format=format;desc.SampleDesc.Count=samples;desc.BindFlags=bind;
        if(!bind){desc.Usage=D3D11_USAGE_STAGING;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;}
        D3D11_SUBRESOURCE_DATA initial{pixels,W*4,0};
        ComPtr<ID3D11Texture2D> t;
        check(d->CreateTexture2D(&desc,pixels?&initial:nullptr,&t));
        return t;
    };
    constexpr auto format=DXGI_FORMAT_B8G8R8A8_UNORM;
    auto dst=texture(format,8,D3D11_BIND_RENDER_TARGET);
    auto z=texture(DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL);
    auto resolved=texture(format,1,D3D11_BIND_RENDER_TARGET);
    auto cpu=texture(format,1,0);
    ComPtr<ID3D11RenderTargetView> rt;
    check(d->CreateRenderTargetView(dst.Get(),nullptr,&rt));
    D3D11_DEPTH_STENCIL_VIEW_DESC ds{};
    ds.Format=DXGI_FORMAT_D32_FLOAT;ds.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
    ComPtr<ID3D11DepthStencilView> dv;
    check(d->CreateDepthStencilView(z.Get(),&ds,&dv));
    ship_triplet::Key key{};
    key.session[0]=key.sourceSession[0]=key.asset[0]=1;
    key.sourcePid=key.revision=key.frame=key.resourceEpoch=key.depthConvention=1;
    key.pose=key.camera=1;key.width=key.viewport[2]=W;key.height=key.viewport[3]=H;
    ship_replacement::DepthCompositor draw(d.Get());
    std::ifstream file(path,std::ios::binary);
    file.exceptions(std::ios::badbit|std::ios::failbit);
    std::vector<UINT> data(W*H);
    ComPtr<ID3D11ShaderResourceView> inputs[8][3];
    for(auto& sample:inputs)for(UINT i=0;i<3;++i){
        file.read(reinterpret_cast<char*>(data.data()),W*H*4);
        auto t=texture(i?DXGI_FORMAT_R32_FLOAT:format,1,D3D11_BIND_SHADER_RESOURCE,data.data());
        check(d->CreateShaderResourceView(t.Get(),nullptr,&sample[i]));
    }
    UINT errors=0;
    const float backgrounds[][4]={{0,0,0,1},{1,1,1,1},{0,0,1,1}};
    for(const auto& bg:backgrounds)for(float limit:{1.f,.91f,-1.f}){
        file.read(reinterpret_cast<char*>(data.data()),W*H*4);
        ComPtr<ID3D11ShaderResourceView> blocker[3];
        if(limit<0){
            UINT colour=0xff000000u|(UINT(bg[0])*0xff0000u)|(UINT(bg[1])*0xff00u)|(UINT(bg[2])*0xffu);
            for(UINT i=0;i<3;++i){
                std::vector<UINT> pixels(W*H,i==0?colour:i==1?0u:3u);
                auto t=texture(i?DXGI_FORMAT_R32_FLOAT:format,1,D3D11_BIND_SHADER_RESOURCE,pixels.data());
                check(d->CreateShaderResourceView(t.Get(),nullptr,&blocker[i]));
            }
        }
        for(bool reverse:{false,true}){
            c->ClearRenderTargetView(rt.Get(),bg);
            c->ClearDepthStencilView(dv.Get(),D3D11_CLEAR_DEPTH,limit<0?1.f:limit,0);
            if(limit<0){
                ID3D11ShaderResourceView* views[]{blocker[0].Get(),blocker[1].Get(),blocker[2].Get()};
                key.owner=key.objectId=3;
                require(draw.draw(rt.Get(),dv.Get(),views,key,
                    ship_replacement::ImageLayout::NativeTarget,100,0x65));
            }
            for(UINT n=0;n<8;++n){
                auto& s=inputs[n];
                ID3D11ShaderResourceView* views[]{s[0].Get(),s[1].Get(),s[2].Get()};
                for(UINT i=1;i<=2;++i){
                    key.owner=key.objectId=reverse?3-i:i;
                    require(draw.draw(rt.Get(),dv.Get(),views,key,
                        ship_replacement::ImageLayout::NativeTarget,100,1u<<n));
                }
            }
            c->ResolveSubresource(resolved.Get(),0,dst.Get(),0,format);
            c->CopyResource(cpu.Get(),resolved.Get());
            D3D11_MAPPED_SUBRESOURCE map{};
            check(c->Map(cpu.Get(),0,D3D11_MAP_READ,0,&map));
            for(UINT y=0;y<H;++y){
                auto row=static_cast<const BYTE*>(map.pData)+map.RowPitch*y;
                auto ref=reinterpret_cast<const BYTE*>(data.data()+W*y);
                for(UINT x=0;x<W*4;++x)if(abs(int(row[x])-int(ref[x]))>1)++errors;
            }
            c->Unmap(cpu.Get(),0);
        }
    }
    printf("FL %x: 18 resolves, %u channels outside 1 LSB\n",level,errors);
    require(!errors);
}

int main(int argc,char** argv){
    try{
        require(argc==2);
        for(auto level:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0})run(level,argv[1]);
    }catch(const std::exception& e){puts(e.what());return 1;}
}
