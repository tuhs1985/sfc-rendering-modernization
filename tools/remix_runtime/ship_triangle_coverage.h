#pragma once
// Optional private visibility pass for exact, unshifted cohort replacement.
// Inputs come from the previously admitted lease, never a new ring read.
#include "ship_triangle_geometry.h"
#include "ship_triangle_shader.h"
#include "ship_triplet_consumer.h"
#include "../native_insertion/cohort_contract.h"
#include "../../src/transport/source_scene_view.h"
#include <algorithm>
#include <d3dcompiler.h>

namespace ship_triangle {
inline bool requested(){
    wchar_t value[2]{};
    return GetEnvironmentVariableW(L"SFC_UE_TRIANGLE_COVERAGE",value,2)==1 && value[0]==L'1';
}
using Matrix=std::array<double,16>;
inline Matrix product(const Matrix& a,const Matrix& b){
    Matrix result{};
    for(unsigned i=0;i<4;++i)for(unsigned j=0;j<4;++j)for(unsigned k=0;k<4;++k)
        result[4*i+j]+=a[4*i+k]*b[4*k+j];
    return result;
}

class Pass {
    static_assert(multi_scene::Owners==256);
    struct Instance {float clip[16];UINT slot,pad[3];};
    struct Owners {UINT names[multi_scene::Owners];float pitch,farDepth;UINT pad[2];};
    struct Targets {
        UINT w=0,h=0,capacity=0;
        ComPtr<ID3D11RenderTargetView> ids;
        ComPtr<ID3D11DepthStencilView> depth;
        ComPtr<ID3D11ShaderResourceView> slots,samples;
    } target;
    struct Draw {const Geometry* mesh=nullptr;Instance data{};};
    Draw draws[multi_scene::Owners]{};
    DWORD revisions[multi_scene::Owners]{};
    DWORD count=0;
    Owners layout{};
    Cache meshes;
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> immediate,recorder;
    ComPtr<ID3D11Buffer> instance,names;
    ComPtr<ID3D11VertexShader> project;
    ComPtr<ID3D11PixelShader> visible,resolve;
    ComPtr<ID3D11InputLayout> input;
    ComPtr<ID3D11RasterizerState> raster;
    ship_triplet::Key stamp{};
    UINT percent=0;
    uint32_t session[4]{},pid=0;

    static ComPtr<ID3DBlob> compile(const char* shader,const char* entry,const char* profile){
        ComPtr<ID3DBlob> code,errors;
        const auto hr=D3DCompile(shader,strlen(shader),nullptr,nullptr,nullptr,entry,profile,
                                 D3DCOMPILE_ENABLE_STRICTNESS,0,&code,&errors);
        if(FAILED(hr)&&errors)throw std::runtime_error(static_cast<const char*>(errors->GetBufferPointer()));
        ship_triplet::checked(hr,"ship triangle shader");return code;
    }
    bool resize(UINT w,UINT h,UINT n){
        if(target.w==w&&target.h==h&&target.capacity>=n)return true;
        Targets next{};next.w=w;next.h=h;next.capacity=n>255?256:255;
        D3D11_TEXTURE2D_DESC desc{};desc.Width=w;desc.Height=h;
        desc.ArraySize=desc.MipLevels=1;desc.SampleDesc.Count=8;
        desc.Format=n>255?DXGI_FORMAT_R16_UINT:DXGI_FORMAT_R8_UINT;
        desc.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
        ComPtr<ID3D11Texture2D> a,b;
        if(FAILED(device->CreateTexture2D(&desc,nullptr,&a))||
           FAILED(device->CreateRenderTargetView(a.Get(),nullptr,&next.ids))||
           FAILED(device->CreateShaderResourceView(a.Get(),nullptr,&next.slots)))return false;
        desc.Format=DXGI_FORMAT_R32_TYPELESS;
        desc.BindFlags=D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE;
        D3D11_DEPTH_STENCIL_VIEW_DESC ds{};ds.Format=DXGI_FORMAT_D32_FLOAT;
        ds.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
        D3D11_SHADER_RESOURCE_VIEW_DESC sr{};sr.Format=DXGI_FORMAT_R32_FLOAT;
        sr.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
        if(FAILED(device->CreateTexture2D(&desc,nullptr,&b))||
           FAILED(device->CreateDepthStencilView(b.Get(),&ds,&next.depth))||
           FAILED(device->CreateShaderResourceView(b.Get(),&sr,&next.samples)))return false;
        target=std::move(next);return true;
    }
    bool collect(const native_cohort::Manifest& m,const multi_scene::Frame& frame,
                 const ship_triplet::Key& key,UINT scale){
        if(!ship_triplet::validKey(key)||key.diagnosticMode||pid!=key.sourcePid||
           memcmp(key.session,session,16)||memcmp(key.sourceSession,session,16)||
           (scale!=100&&scale!=125&&scale!=150&&scale!=200)||
           !native_cohort::valid(m,frameSession())||m.hash!=key.pose||m.hash!=key.camera||
           m.frame!=key.frame||m.frame!=frame.frame||m.sequence!=frame.sequence||
           m.hash!=frame.checksum||m.anchor!=frame.anchor||m.revision!=frame.revision||
           !multi_scene::valid(frame))return false;
        bool ready=true;
        Matrix vp{};
        for(UINT i=0;i<m.count;++i){
            const auto& member=m.members[i];
            auto& draw=draws[i];
            draw.mesh=meshes.find(member.asset,member.content);
            ready&=draw.mesh!=nullptr;
            const live_owner::Row* row=nullptr;
            for(UINT j=0;j<frame.count;++j){
                const auto& r=frame.rows[j];
                if(r[1]==member.owner&&r[5]==member.model&&r[6]==member.source&&r[7]==member.revision){
                    row=&r;break;
                }
            }
            if(!row)return false;
            sfc_source_view::Row raw{};
            memcpy(raw.data(),row->data(),sizeof(raw));
            sfc_source_view::Pose pose{};
            if(!sfc_source_view::pose(raw,pose))return false;
            if(i==0){
                for(unsigned k=0;k<4;++k)if(std::abs(pose.viewport[k]-key.viewport[k])>=.001)return false;
                const auto& p=pose.projection;
                if(p[0]<=0||p[5]<=0||p[10]>-1||p[11]>=0||p[12]!=0||p[13]!=0||p[14]!=-1||p[15]!=0)return false;
                layout.pitch=float(.5*(std::min)(p[0]*((key.viewport[2]*scale+99)/100),
                                                   p[5]*((key.viewport[3]*scale+99)/100)));
                layout.farDepth=float(-p[10]);
                if(!std::isfinite(layout.pitch)||layout.pitch<=0)return false;
                // Match UE's camera-left translation for this specific output.
                auto view=pose.view;
                view[3]+=m.comparisonViewX;
                vp=product(p,view);
            }
            const auto clip=product(vp,pose.model);
            for(unsigned k=0;k<16;++k){
                draw.data.clip[k]=float(clip[k]);
                if(!std::isfinite(draw.data.clip[k]))return false;
            }
            draw.data.slot=i+1;
            layout.names[i]=member.owner;revisions[i]=member.revision;
        }
        return ready;
    }
    DWORD sourceWords[4]{};
    const DWORD* frameSession()const{return sourceWords;}
public:
    Pass(ID3D11Device* d,const uint32_t* identity,DWORD sourcePid):
        meshes(d,identity,sourcePid),device(d),pid(sourcePid){
        using ship_triplet::checked;
        memcpy(session,identity,16);memcpy(sourceWords,identity,16);
        d->GetImmediateContext(&immediate);
        checked(d->CreateDeferredContext(0,&recorder),"triangle context");
        auto vs=compile(visibilityShader,"Project","vs_4_1");
        auto ps=compile(visibilityShader,"Visible","ps_4_1");
        auto aa=compile(resolveShader,"Resolve","ps_4_1");
        checked(d->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),nullptr,&project),"triangle VS");
        checked(d->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&visible),"triangle PS");
        checked(d->CreatePixelShader(aa->GetBufferPointer(),aa->GetBufferSize(),nullptr,&resolve),"triangle resolve");
        D3D11_INPUT_ELEMENT_DESC element{"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
        checked(d->CreateInputLayout(&element,1,vs->GetBufferPointer(),vs->GetBufferSize(),&input),"triangle input");
        D3D11_RASTERIZER_DESC r{};r.FillMode=D3D11_FILL_SOLID;r.CullMode=D3D11_CULL_NONE;
        r.DepthClipEnable=TRUE;r.MultisampleEnable=TRUE;
        checked(d->CreateRasterizerState(&r,&raster),"triangle raster");
        D3D11_BUFFER_DESC cb{};cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;cb.ByteWidth=sizeof(Instance);
        checked(d->CreateBuffer(&cb,nullptr,&instance),"triangle placement");
        cb.ByteWidth=sizeof(Owners);
        checked(d->CreateBuffer(&cb,nullptr,&names),"triangle owners");
    }
    void poll()noexcept{meshes.poll();}
    UINT uploads()const{return meshes.uploads();}
#ifdef SFC_STANDALONE_TRIANGLE_PROBE
    UINT probeOwner(UINT slot)const{return slot&&slot<=count?layout.names[slot-1]:0;}
    void probeViews(ID3D11ShaderResourceView** out)const{out[0]=target.slots.Get();out[1]=target.samples.Get();}
#endif
    bool matches(const ship_triplet::Key& k,UINT scale)const{
        if(!count||percent!=scale||stamp.frame!=k.frame||stamp.pose!=k.pose||stamp.camera!=k.camera||
           stamp.resourceEpoch!=k.resourceEpoch||stamp.width!=k.width||stamp.height!=k.height||
           memcmp(stamp.viewport,k.viewport,16)||memcmp(k.session,session,16)||memcmp(k.sourceSession,session,16)||
           k.sourcePid!=pid||k.objectId!=k.owner)return false;
        for(UINT i=0;i<count;++i)if(layout.names[i]==k.owner&&revisions[i]==k.revision)return true;
        return false;
    }
    bool prepare(const native_cohort::Manifest& m,const multi_scene::Frame& frame,
                 const ship_triplet::Key& key,UINT scale){
        count=0;
        if(!collect(m,frame,key,scale)||!resize(key.width,key.height,m.count))return false;
        auto* c=recorder.Get();c->ClearState();
        const float empty[4]{};
        c->ClearRenderTargetView(target.ids.Get(),empty);
        c->ClearDepthStencilView(target.depth.Get(),D3D11_CLEAR_DEPTH,1,0);
        auto* rt=target.ids.Get();c->OMSetRenderTargets(1,&rt,target.depth.Get());
        const auto* v=key.viewport;
        D3D11_VIEWPORT viewport{float(v[0]),float(v[1]),float(v[2]),float(v[3]),0,1};
        c->RSSetViewports(1,&viewport);c->RSSetState(raster.Get());
        c->IASetInputLayout(input.Get());c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->VSSetShader(project.Get(),nullptr,0);c->PSSetShader(visible.Get(),nullptr,0);
        auto* cb=instance.Get();c->VSSetConstantBuffers(0,1,&cb);c->PSSetConstantBuffers(0,1,&cb);
        c->UpdateSubresource(names.Get(),0,nullptr,&layout,0,0);
        constexpr UINT stride=12,offset=0;
        for(UINT i=0;i<m.count;++i){
            const auto& draw=draws[i];
            auto* vb=draw.mesh->vertices.Get();
            c->IASetVertexBuffers(0,1,&vb,&stride,&offset);
            c->IASetIndexBuffer(draw.mesh->indices.Get(),DXGI_FORMAT_R32_UINT,0);
            c->UpdateSubresource(cb,0,nullptr,&draw.data,0,0);
            c->DrawIndexed(draw.mesh->count,0,0);
        }
        ComPtr<ID3D11CommandList> list;
        if(FAILED(c->FinishCommandList(FALSE,&list)))return false;
        immediate->ExecuteCommandList(list.Get(),TRUE);
        stamp=key;percent=scale;count=m.count;
        return matches(key,scale);
    }
    void bind(ID3D11DeviceContext* c)const{
        auto* cb=names.Get();c->PSSetConstantBuffers(1,1,&cb);
        ID3D11ShaderResourceView* inputs[]{target.slots.Get(),target.samples.Get()};
        c->PSSetShaderResources(3,2,inputs);c->PSSetShader(resolve.Get(),nullptr,0);
    }
};
} // namespace ship_triangle
