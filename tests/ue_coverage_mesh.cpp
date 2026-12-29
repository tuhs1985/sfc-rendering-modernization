// Offline SFC coverage lab. One UE triplet shared across a process boundary.
// Replay an indexed hull directly into native MSAA. The second MRT and readback
// exist only for measurement. Never present, hook, or modify a game process.
#include "ue_coverage_mesh_wire.h"
#include <algorithm>
#include "ue_mesh_shader.h"
namespace coverage_lab {
static void exercise(Device& gpu,const Scene& s,Views& views,D3D_FEATURE_LEVEL fl){
    auto* d=gpu.d.Get();auto* c=gpu.c.Get();
    auto vs=[&](const char* name){
        auto b=compile(name,"vs_4_1");ComPtr<ID3D11VertexShader> shader;
        check(d->CreateVertexShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,&shader));return shader;
    };
    auto ps=[&](const char* name){
        auto b=compile(name,"ps_4_1");ComPtr<ID3D11PixelShader> shader;
        check(d->CreatePixelShader(b->GetBufferPointer(),b->GetBufferSize(),nullptr,&shader));return shader;
    };
    auto buffer=[&](UINT n,const void* data,UINT bind){
        D3D11_BUFFER_DESC desc{};desc.ByteWidth=n;desc.Usage=D3D11_USAGE_IMMUTABLE;desc.BindFlags=bind;
        D3D11_SUBRESOURCE_DATA initial{data,0,0};ComPtr<ID3D11Buffer> b;
        check(d->CreateBuffer(&desc,&initial,&b));return b;
    };
    std::ifstream fileGuard("guard.bin",std::ios::binary);
    const bool guarded=fileGuard.good();
    ComPtr<ID3D11Buffer> guard;
    if(guarded){
        float values[12]{};
        need(bool(fileGuard.read(reinterpret_cast<char*>(values),16)),"guard parameters");
        for(int i=0;i<4;++i)need(isfinite(values[i])&&values[i]>0,"invalid guard");
        for(UINT i=0;i<s.ships;++i)values[i+4]=s.poses[i].bias;
        guard=buffer(sizeof(values),values,D3D11_BIND_CONSTANT_BUFFER);
        c->PSSetConstantBuffers(1,1,guard.GetAddressOf());
    }
    auto hull=vs("Hull"),fullscreen=vs("Full");auto shade=ps(guarded?"GuardVisibility":"Shade"),inspect=ps("Inspect");
    auto code=compile("Hull","vs_4_1");
    D3D11_INPUT_ELEMENT_DESC elem{"POSITION",0,DXGI_FORMAT_R32G32B32A32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
    ComPtr<ID3D11InputLayout> layout;check(d->CreateInputLayout(&elem,1,code->GetBufferPointer(),code->GetBufferSize(),&layout));
    auto vb=buffer(16*s.vertices,s.clip.data(),D3D11_BIND_VERTEX_BUFFER);
    auto ib=buffer(4*s.indices,s.faces.data(),D3D11_BIND_INDEX_BUFFER);
    std::vector<ComPtr<ID3D11Buffer>> poses;
    for(UINT i=0;i<s.ships;++i){
        const auto& m=s.poses[i];
        struct Params { float sx,sy,dx,dy,bias; UINT owner,w,h;float translation[4]; };
        Params param{m.sx,m.sy,m.dx,m.dy,m.bias,i+1,s.width,s.height,{}};
        memcpy(param.translation,m.translation,sizeof(m.translation));
        static_assert(sizeof(Params)==48);
        poses.push_back(buffer(sizeof(param),&param,D3D11_BIND_CONSTANT_BUFFER));
    }
    const UINT w=s.width,h=s.height;
    auto colour=gpu.texture(w,h,bgra,8,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE);
    auto ids=gpu.texture(w,h,DXGI_FORMAT_R32_UINT,8,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE);
    auto depth=gpu.texture(w,h,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE);
    ComPtr<ID3D11RenderTargetView> rt,tag;
    check(d->CreateRenderTargetView(colour.Get(),nullptr,&rt));check(d->CreateRenderTargetView(ids.Get(),nullptr,&tag));
    D3D11_DEPTH_STENCIL_VIEW_DESC desc{};desc.Format=DXGI_FORMAT_D32_FLOAT;desc.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
    ComPtr<ID3D11DepthStencilView> dv;check(d->CreateDepthStencilView(depth.Get(),&desc,&dv));
    D3D11_RASTERIZER_DESC rs{};rs.FillMode=D3D11_FILL_SOLID;rs.CullMode=D3D11_CULL_NONE;
    rs.MultisampleEnable=TRUE;rs.DepthClipEnable=TRUE;ComPtr<ID3D11RasterizerState> raster;
    check(d->CreateRasterizerState(&rs,&raster));c->RSSetState(raster.Get());
    D3D11_VIEWPORT vp{0,0,float(w),float(h),0,1};c->RSSetViewports(1,&vp);
    c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    c->IASetInputLayout(layout.Get());UINT stride=16,offset=0;
    c->IASetVertexBuffers(0,1,vb.GetAddressOf(),&stride,&offset);c->IASetIndexBuffer(ib.Get(),DXGI_FORMAT_R32_UINT,0);
    c->VSSetShader(hull.Get(),nullptr,0);c->PSSetShader(shade.Get(),nullptr,0);
    ID3D11ShaderResourceView* src[]={views[0].Get(),views[1].Get(),views[2].Get()};c->PSSetShaderResources(0,3,src);
    ID3D11RenderTargetView* targets[]={rt.Get(),tag.Get()};
    auto draw=[&](bool reverse,bool debug){
        c->OMSetRenderTargets((debug||guarded)?2:1,targets,dv.Get());
        float zero[4]={};c->ClearRenderTargetView(rt.Get(),zero);
        if(debug)c->ClearRenderTargetView(tag.Get(),zero);
        c->ClearDepthStencilView(dv.Get(),D3D11_CLEAR_DEPTH,1,0);
        for(UINT i=0;i<s.ships;++i){
            auto* param=poses[reverse?s.ships-i-1:i].Get();
            c->VSSetConstantBuffers(0,1,&param);c->PSSetConstantBuffers(0,1,&param);
            c->DrawIndexed(s.indices,0,0);
        }
    };
    for(int i=0;i<8;++i)draw(false,false);
    auto clock=gpu.query(D3D11_QUERY_TIMESTAMP_DISJOINT);
    std::array<ComPtr<ID3D11Query>,61> stamps;
    for(auto& q:stamps)q=gpu.query(D3D11_QUERY_TIMESTAMP);
    c->Begin(clock.Get());
    for(size_t i=0;i<stamps.size();++i){
        if(i)draw(i%2!=0,false);
        c->End(stamps[i].Get());
    }
    c->End(clock.Get());c->Flush();
    auto freq=gpu.wait<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(clock.Get());
    need(!freq.Disjoint && freq.Frequency,"timestamp discontinuity");
    std::vector<double> times;UINT64 prev=0;
    for(auto& q:stamps){
        const auto t=gpu.wait<UINT64>(q.Get());if(prev)times.push_back(1000.*double(t-prev)/double(freq.Frequency));prev=t;
    }
    std::sort(times.begin(),times.end());
    printf("FL %x %ux%u %u hulls: GPU clear + draw median %.4f p95 %.4f ms, 60 frames\n",
           fl,w,h,s.ships,times.at(29),times.at(56));
    draw(fl==D3D_FEATURE_LEVEL_11_0,true);
    c->OMSetRenderTargets(0,nullptr,nullptr);
    ComPtr<ID3D11ShaderResourceView> a,b,z;
    check(d->CreateShaderResourceView(colour.Get(),nullptr,&a));check(d->CreateShaderResourceView(ids.Get(),nullptr,&b));
    D3D11_SHADER_RESOURCE_VIEW_DESC sr{};sr.Format=DXGI_FORMAT_R32_FLOAT;sr.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
    check(d->CreateShaderResourceView(depth.Get(),&sr,&z));
    ID3D11ShaderResourceView* read[]={a.Get(),b.Get(),z.Get()};c->PSSetShaderResources(3,3,read);
    c->VSSetShader(fullscreen.Get(),nullptr,0);c->PSSetShader(inspect.Get(),nullptr,0);c->IASetInputLayout(nullptr);
    if(guarded){
        // Separate MSAA destination for verification only. Covers one 1:1
        // camera view. A production budget cannot assume these extra buffers.
        auto finalColour=gpu.texture(w,h,bgra,8,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE);
        auto finalIds=gpu.texture(w,h,DXGI_FORMAT_R32_UINT,8,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE);
        auto finalDepth=gpu.texture(w,h,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE);
        ComPtr<ID3D11RenderTargetView> cr,ir;
        ComPtr<ID3D11DepthStencilView> zd;
        check(d->CreateRenderTargetView(finalColour.Get(),nullptr,&cr));
        check(d->CreateRenderTargetView(finalIds.Get(),nullptr,&ir));
        check(d->CreateDepthStencilView(finalDepth.Get(),&desc,&zd));
        ID3D11RenderTargetView* dst[]={cr.Get(),ir.Get()};
        auto resolve=ps("ResolveGuard");
        D3D11_DEPTH_STENCIL_DESC dd{};dd.DepthEnable=true;
        dd.DepthFunc=D3D11_COMPARISON_ALWAYS;dd.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ALL;
        ComPtr<ID3D11DepthStencilState> writes;
        check(d->CreateDepthStencilState(&dd,&writes));
        c->OMSetDepthStencilState(writes.Get(),0);c->OMSetRenderTargets(2,dst,zd.Get());
        c->PSSetShader(resolve.Get(),nullptr,0);c->Draw(3,0);
        c->OMSetRenderTargets(0,nullptr,nullptr);c->OMSetDepthStencilState(nullptr,0);
        c->PSSetShader(inspect.Get(),nullptr,0);
        ComPtr<ID3D11ShaderResourceView> ca,ibv,zz;
        check(d->CreateShaderResourceView(finalColour.Get(),nullptr,&ca));
        check(d->CreateShaderResourceView(finalIds.Get(),nullptr,&ibv));
        check(d->CreateShaderResourceView(finalDepth.Get(),&sr,&zz));
        ID3D11ShaderResourceView* output[]={ca.Get(),ibv.Get(),zz.Get()};
        c->PSSetShaderResources(3,3,output);
    }
    const auto format=DXGI_FORMAT_R32G32B32A32_UINT;
    auto out=gpu.texture(w*4,h*2,format,1,D3D11_BIND_RENDER_TARGET);
    auto stage=gpu.texture(w*4,h*2,format,1,0);
    ComPtr<ID3D11RenderTargetView> view;check(d->CreateRenderTargetView(out.Get(),nullptr,&view));
    vp.Width*=4;vp.Height*=2;c->RSSetViewports(1,&vp);c->OMSetRenderTargets(1,view.GetAddressOf(),nullptr);
    c->Draw(3,0);c->CopyResource(stage.Get(),out.Get());
    D3D11_MAPPED_SUBRESOURCE mapped{};check(c->Map(stage.Get(),0,D3D11_MAP_READ,0,&mapped));
    std::ofstream file;std::vector<UINT> row(12*w);
    if(s.ships==2)file.open(fl==D3D_FEATURE_LEVEL_10_1?"fl101.bin":"fl110.bin",std::ios::binary);
    UINT bad=0;std::array<UINT,7> counts{};
    for(UINT y=0;y<2*h;++y){
        auto* p=reinterpret_cast<const UINT*>(static_cast<BYTE*>(mapped.pData)+mapped.RowPitch*y);
        for(UINT i=0;i<4*w;++i){
            const auto id=p[i*4]&255;
            if(id>s.ships)++bad;else ++counts[id];
            if(s.ships==2)memcpy(row.data()+3*i,p+4*i,12);
        }
        if(s.ships==2)file.write(reinterpret_cast<char*>(row.data()),row.size()*4);
    }
    c->Unmap(stage.Get(),0);
    printf("missing donors %u, samples per ship",bad);for(UINT i=1;i<=s.ships;++i)printf(" %u",counts[i]);puts("");
    for(UINT i=1;i<=s.ships;++i)need(counts[i]>0,"missing hull");
    need(!bad,"missing donor requires fallback");c->ClearState();c->Flush();
}
} // namespace coverage_lab

int wmain(int argc,wchar_t** argv){
    using namespace coverage_lab;
    try{
        need(argc==1||argc==5,"arguments");
        if(argc==5){FILE* log=nullptr;need(!freopen_s(&log,"child.log","w",stdout),"log");}
        Scene s{};std::ifstream f("scene.bin",std::ios::binary);s.read(f);
        if(argc==1){publish(s,f);return 0;}
        const auto pid=DWORD(std::stoul(argv[2]));
        Ticket t{{pid,DWORD(std::stoul(argv[3])),601,1573},std::stoull(argv[4]),pid,7,91};
        HANDLE map=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,argv[1]);need(map!=nullptr,"open");
        auto* pool=static_cast<game_output::Pool*>(MapViewOfFile(map,FILE_MAP_ALL_ACCESS,0,0,sizeof(game_output::Pool)));
        need(pool!=nullptr,"view");
        acquire(*pool,t,s);
        for(auto fl:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0}){
            Device gpu(fl);
            auto views=import_triplet(gpu,*pool,t,s);exercise(gpu,s,views,fl);
        }
        auto& slot=pool->slots[0];
        need(matches(*pool,t,s,0),"changed before ACK");
        slot.ack_session=slot.packet.session;
        slot.ack_epoch=slot.packet.resource_epoch;
        slot.ack_sequence=slot.packet.sequence;
        need(InterlockedCompareExchange(&slot.state,output_wire::acknowledged,output_wire::acquired)==
             output_wire::acquired,"failed ACK");
        UnmapViewOfFile(pool);CloseHandle(map);
    }catch(const std::exception& e){puts(e.what());return 1;}
}
