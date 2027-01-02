// Test-only output for a recorded UE world. No game device, shared game
// framebuffer, previous colour, SFC depth or suppression mask is available.
#include "ue_return_frame.h"
#include "ue_output_normalizer.h"
#include "ue_scene_units.h"
#include "ship_interior_aa.h"
#include <fcntl.h>
#include <io.h>
#ifdef SFC_WORLD_METER
#include "ue_exclusive_world_meter.h"
#endif
#if defined(SFC_WORLD_ONCE) != defined(SFC_WORLD_SCENE_SHADER)
#error Whole-scene dispatch and its private shader must be selected together
#endif

namespace {
constexpr UINT Wide=2*W,High=2*H;
void take(void* dest,size_t bytes){need(fread(dest,1,bytes,stdin)==bytes,"short world input");}

struct WorldInput {
    ship_triplet::Key key{};
    multi_scene::Frame f{};
    native_cohort::Manifest m{};
    sfc_ue_export::OwnerTable owners{};
    float projection[16]{};

    WorldInput(){
        float view[16],vp[6];
        take(key.session,16);take(&key.sourcePid,4);
        take(&key.frame,4);take(&m.count,4);
        take(view,64);take(projection,64);take(key.viewport,16);
        need(m.count&&m.count<=multi_scene::Owners&&key.frame&&key.sourcePid,"scene header");
        for(UINT j=0;j<4;++j)vp[j]=float(key.viewport[j]);
        vp[4]=vp[2]*.5f;vp[5]=vp[3]*.5f;
        need(vp[2]>0&&vp[3]>0&&vp[0]+vp[2]<=W&&vp[1]+vp[3]<=H,"viewport");
        memcpy(m.session,key.session,16);memcpy(key.sourceSession,key.session,16);
        key.resourceEpoch=key.depthConvention=1;key.width=W;key.height=H;
        // The standalone AA helper requires a nonzero tick and a local
        // reference member. Neither determines the UE camera or membership.
        f.frame=m.frame=key.frame;
        f.sequence=f.offered=m.sequence=m.output=key.frame;
        owners.count=f.count=m.count;
        for(UINT i=0;i<m.count;++i){
            auto& r=f.rows[i];
            auto& member=m.members[i];
            take(&member.owner,4);take(&member.revision,4);
            take(&member.model,4);take(&member.source,4);take(member.content,32);
            // Asset is a dense local catalog index. A fragment revision
            // can carry the high bit and must retain its full identity.
            member.asset=i+1;
            for(UINT j=0;j<i;++j){
                const auto& other=m.members[j];
                if(!memcmp(other.content,member.content,sizeof(member.content))){
                    member.asset=other.asset;
                    break;
                }
            }
            owners.ids[i]=r[1]=member.owner;r[2]=key.frame;
            r[4]=r[47]=r[48]=1;r[94]=key.frame;
            r[5]=member.model;r[6]=member.source;r[7]=member.revision;
            take(r.data()+8,64);memcpy(r.data()+49,view,64);
            memcpy(r.data()+66,projection,64);memcpy(r.data()+83,vp,24);
        }
        select(0);
        f.anchor=m.anchor=key.owner;f.revision=m.revision=key.revision;
        key.camera=key.pose=m.hash=f.checksum=multi_scene::checksum(f);
        m.checksum=native_cohort::checksum(m);
        need(multi_scene::valid(f),"invalid local world frame");
        need(native_cohort::valid(m,m.session),"invalid local world membership");
    }
    void select(UINT i){
        const auto& member=m.members[i];
        key.owner=key.objectId=member.owner;key.revision=member.revision;
        memcpy(key.asset,member.content,sizeof(key.asset));
    }
};

// A separate unlit UE target. Only the active rectangle belongs to the
// camera. Average its four 200% samples before the multisampled ship pass.
struct Backdrop {
    ComPtr<ID3D11VertexShader> vertex;
    ComPtr<ID3D11PixelShader> pixel;
    ComPtr<ID3D11ShaderResourceView> src;
    ComPtr<ID3D11Buffer> constants;

    void prepare(Device& g,const UINT* vp,const std::vector<UINT>& pixels){
        static const char shader[]=R"(
Texture2D<float4> sky:register(t0);
cbuffer Window:register(b0){uint2 origin;uint2 span;}
float4 VS(uint i:SV_VertexID):SV_Position {
        return float4(i==1?3:-1,i==2?-3:1,0,1);
}
float4 PS(float4 pos:SV_Position):SV_Target {
        int3 p=int3((uint2(pos.xy)-origin)*2,0);
        return float4((sky.Load(p).rgb+sky.Load(p,int2(1,0)).rgb+
                       sky.Load(p,int2(0,1)).rgb+sky.Load(p,int2(1,1)).rgb)*0.25,0);
})";
        ComPtr<ID3DBlob> vs,ps;
        check(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"VS","vs_5_0",0,0,&vs,nullptr));
        check(D3DCompile(shader,sizeof(shader)-1,nullptr,nullptr,nullptr,"PS","ps_5_0",0,0,&ps,nullptr));
        check(g.d->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),nullptr,&vertex));
        check(g.d->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&pixel));
        auto sky=g.texture(Wide,High,bgra,1,D3D11_BIND_SHADER_RESOURCE);
        D3D11_BOX box{0,0,0,2*vp[2],2*vp[3],1};
        g.c->UpdateSubresource(sky.Get(),0,&box,pixels.data(),4*Wide,0);
        check(g.d->CreateShaderResourceView(sky.Get(),nullptr,&src));
        D3D11_BUFFER_DESC cb{};cb.ByteWidth=16;cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        D3D11_SUBRESOURCE_DATA init{};init.pSysMem=vp;
        check(g.d->CreateBuffer(&cb,&init,&constants));
    }
    void draw(Target& out,const UINT* vp){
        auto& g=out.gpu;
        D3D11_VIEWPORT viewport{float(vp[0]),float(vp[1]),float(vp[2]),float(vp[3]),0,1};
        g.c->ClearState();
        g.c->RSSetViewports(1,&viewport);
        g.c->OMSetRenderTargets(1,out.rt.GetAddressOf(),nullptr);
        g.c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        g.c->VSSetShader(vertex.Get(),nullptr,0);
        g.c->PSSetShader(pixel.Get(),nullptr,0);
        g.c->PSSetConstantBuffers(0,1,constants.GetAddressOf());
        g.c->PSSetShaderResources(0,1,src.GetAddressOf());
        g.c->Draw(3,0);
        g.c->ClearState();
    }
};

void render(WorldInput& s,bool hasSky){
    Device gpu(D3D_FEATURE_LEVEL_11_0);
    auto* c=gpu.c.Get();auto* d=gpu.d.Get();
    auto& key=s.key;
    auto* vp=key.viewport;
    auto edges=std::make_unique<ship_triangle::Pass>(d,key.session,key.sourcePid);
    need(!edges->prepare(s.m,s.f,key,200),"expected cold geometry");
    for(UINT i=0;i<s.m.count;++i)edges->poll();
    UINT unique=0;
    for(UINT i=0;i<s.m.count;++i){
        bool first=true;
        for(UINT j=0;j<i;++j)
            if(!memcmp(s.m.members[i].content,s.m.members[j].content,32))first=false;
        if(first)++unique;
    }
    need(edges->uploads()==unique,"missing or duplicated geometry");
    ComPtr<ID3D11Texture2D> raw[3],textures[3];
    ID3D11Texture2D* targets[3];
    Views views;
    std::vector<UINT> data(Wide*High);
    for(UINT i=0;i<3;++i){
        const auto fmt=i?DXGI_FORMAT_R32_FLOAT:bgra;
        raw[i]=gpu.texture(Wide,High,fmt,1,D3D11_BIND_SHADER_RESOURCE);
        take(data.data(),data.size()*4);
        c->UpdateSubresource(raw[i].Get(),0,nullptr,data.data(),Wide*4,0);
        textures[i]=gpu.texture(Wide,High,fmt,1,D3D11_BIND_SHADER_RESOURCE|D3D11_BIND_RENDER_TARGET);
        targets[i]=textures[i].Get();
        check(d->CreateShaderResourceView(targets[i],nullptr,&views[i]));
    }
    if(hasSky)take(data.data(),data.size()*4);
    need(fgetc(stdin)==EOF,"unexpected extra input");
    sfc_ue_output::Normalizer normalizer(d);
    auto active=normalizer.bind_inputs(raw[0].Get(),raw[1].Get(),raw[2].Get());
    active.width=vp[2]*2;active.height=vp[3]*2;
    const auto target=normalizer.bind_targets(targets);
    const auto* p=s.projection;
    ship_interior::Pass filter;
    need(filter.init(d,1),"Adaptive init");
    auto* colour=views[0].Get();
    auto* depth=views[1].Get();
    auto* ids=views[2].Get();
    const ship_interior::Lens lens{std::min(p[0]*vp[2],p[5]*vp[3]),-p[10],0};
    Target out(gpu);
    Backdrop sky;
    if(hasSky)sky.prepare(gpu,vp,data);
    auto draw=[&](auto mark){
        s.select(0);
        normalizer.draw(c,active,target,2*vp[0],2*vp[1],p[10],float(sfc_ue_units::DepthNumerator(p[11])),key.owner,&s.owners);
        mark(1);
        auto* filtered=filter.apply(c,colour,depth,ids,lens);
        need(filtered&&filtered!=colour,"Adaptive resolve");
        mark(2);
        // Colour writes set alpha to 1 for each covered sample. Clear alpha to
        // zero so the resolved byte independently records exact 8x coverage.
        const float black[]={0,0,0,0};
        c->ClearRenderTargetView(out.rt.Get(),black);
        c->ClearDepthStencilView(out.dv.Get(),D3D11_CLEAR_DEPTH,1,0);
        if(hasSky)sky.draw(out,vp);
        mark(3);
        need(edges->prepare(s.m,s.f,key,200),"Geometry AA");
        ID3D11ShaderResourceView* src[]={filtered,depth,ids};
        UINT passes=s.m.count;
#ifdef SFC_WORLD_ONCE
        // Only a complete isolated world, with no native draws between owners.
        // The indexed visibility pass above still draws every submitted mesh.
        for(UINT i=0;i<s.m.count;++i){
            s.select(i);
            need(ship_triplet::validKey(key)&&edges->matches(key,200),"missing scene member");
        }
        passes=1;
#endif
        for(UINT i=0;i<passes;++i){
            s.select(i);
            need(out.compositor.draw(out.rt.Get(),out.dv.Get(),src,key,
                 ship_replacement::ImageLayout::NativeTarget,200,edges.get(),nullptr,colour),"world resolve");
        }
        mark(4);
        c->ResolveSubresource(out.resolved.Get(),0,out.target.Get(),0,bgra);
        mark(5);
    };
#ifdef SFC_WORLD_METER
    StageMeter(gpu).exercise(out,draw);
#else
    draw([](UINT){});
    const auto pixels=read(gpu,out.resolved.Get(),W,H);
    need(fwrite(pixels.data(),4,pixels.size(),stdout)==pixels.size(),"write image");
#endif
}
}
int main(int argc,char** argv){
    try{
        _setmode(_fileno(stdin),_O_BINARY);
        _setmode(_fileno(stdout),_O_BINARY);
        need(sfc_spatial::percent()==200,"expected 200 percent");
        const auto scene=std::make_unique<WorldInput>();
        need(argc==1||(argc==2&&strcmp(argv[1],"--sky")==0),"unexpected world option");
        render(*scene,argc==2);
        return 0;
    }catch(const std::exception& ex){fprintf(stderr,"world: %s\n",ex.what());return 1;}
}
