// Optional comparison arm for the offline test. Hardware sample ownership
// replaces the sampled mask here, independently of the SMAA toggle.
#include "ue_smaa_surface.h"
class Indexed {
    std::unique_ptr<Surface> surface;
    Device& gpu;
    ComPtr<ID3D11VertexShader> vertex;
    ComPtr<ID3D11PixelShader> pixel;
    ComPtr<ID3D11InputLayout> layout;
    ComPtr<ID3D11RasterizerState> raster;
    ComPtr<ID3D11Texture2D> audit;
    ComPtr<ID3D11RenderTargetView> auditTarget;
    ComPtr<ID3D11Buffer> vb,ib;
    std::vector<ComPtr<ID3D11Buffer>> poses;
    Scene s{};
    ComPtr<ID3D11Buffer> buffer(UINT n,const void* data,UINT bind){
        D3D11_BUFFER_DESC desc{};desc.ByteWidth=n;desc.Usage=D3D11_USAGE_IMMUTABLE;desc.BindFlags=bind;
        D3D11_SUBRESOURCE_DATA initial{data,0,0};ComPtr<ID3D11Buffer> b;
        check(gpu.d->CreateBuffer(&desc,&initial,&b));return b;
    }
public:
    bool guarded()const{return surface!=nullptr;}
    explicit Indexed(Device& g,bool trace=true,bool guard=false):gpu(g){
        if(guard)surface=std::make_unique<Surface>(gpu);
        auto code=coverage_lab::compile("Hull","vs_4_1");
        check(gpu.d->CreateVertexShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&vertex));
        D3D11_INPUT_ELEMENT_DESC elem{"POSITION",0,DXGI_FORMAT_R32G32B32A32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
        check(gpu.d->CreateInputLayout(&elem,1,code->GetBufferPointer(),code->GetBufferSize(),&layout));
        auto ps=coverage_lab::compile(guard?"GuardOwner":"Scaled","ps_4_1");
        check(gpu.d->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&pixel));
        D3D11_RASTERIZER_DESC rs{};rs.FillMode=D3D11_FILL_SOLID;rs.CullMode=D3D11_CULL_NONE;
        rs.MultisampleEnable=TRUE;rs.DepthClipEnable=TRUE;
        check(gpu.d->CreateRasterizerState(&rs,&raster));
        if(!trace)return;
        audit=gpu.texture(W,H,bgra,8,D3D11_BIND_RENDER_TARGET);
        check(gpu.d->CreateRenderTargetView(audit.Get(),nullptr,&auditTarget));
    }
    void load(const Frame& f){
        std::ifstream file("pose-"+std::to_string(f.tick)+".bin",std::ios::binary);
        s.read(file);need(s.ships==f.ships && s.width==W && s.height==H,"wrong pose");
        vb=buffer(16*s.vertices,s.clip.data(),D3D11_BIND_VERTEX_BUFFER);
        ib=buffer(4*s.indices,s.faces.data(),D3D11_BIND_INDEX_BUFFER);
        poses.clear();
        for(UINT i=0;i<s.ships;++i){
            const auto& m=s.poses[i];
            struct Params { float sx,sy,dx,dy,bias; UINT owner,w,h;float translation[4]; };
            Params param{m.sx,m.sy,m.dx,m.dy,m.bias,i+1,W,H,{}};
            memcpy(param.translation,m.translation,sizeof(m.translation));
            poses.push_back(buffer(sizeof(param),&param,D3D11_BIND_CONSTANT_BUFFER));
        }
    }
    void render(Target& target,const Frame& f,ID3D11ShaderResourceView* view,bool measure){
        auto* c=gpu.c.Get();c->ClearState();
        c->RSSetState(raster.Get());D3D11_VIEWPORT vp{0,0,float(W),float(H),0,1};c->RSSetViewports(1,&vp);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->IASetInputLayout(layout.Get());UINT stride=16,offset=0;
        c->IASetVertexBuffers(0,1,vb.GetAddressOf(),&stride,&offset);c->IASetIndexBuffer(ib.Get(),DXGI_FORMAT_R32_UINT,0);
        c->VSSetShader(vertex.Get(),nullptr,0);c->PSSetShader(pixel.Get(),nullptr,0);
        ID3D11ShaderResourceView* src[]={view,f.views[1].Get(),f.views[2].Get()};c->PSSetShaderResources(0,3,src);
        ID3D11RenderTargetView* targets[]={target.rt.Get(),auditTarget.Get()};
        c->OMSetRenderTargets(measure?1:2,targets,target.dv.Get());
        float bg[4]={21.f/255,33.f/255,61.f/255,0};c->ClearRenderTargetView(target.rt.Get(),bg);
        if(!measure){float clear[4]={};c->ClearRenderTargetView(auditTarget.Get(),clear);}
        c->ClearDepthStencilView(target.dv.Get(),D3D11_CLEAR_DEPTH,1,0);
        if(surface)surface->start(c);
        for(auto& p:poses){
            c->VSSetConstantBuffers(0,1,p.GetAddressOf());c->PSSetConstantBuffers(0,1,p.GetAddressOf());
            c->DrawIndexed(s.indices,0,0);
        }
        if(surface)surface->finish(c,target,targets,measure);
        c->ClearState();
        c->ResolveSubresource(target.resolved.Get(),0,target.target.Get(),0,bgra);
    }
    void save(Target& target,const Frame& f,const std::string& name){
        auto pixels=read(gpu,target.resolved.Get(),W,H);
        gpu.c->ResolveSubresource(target.resolved.Get(),0,audit.Get(),0,bgra);
        auto flags=read(gpu,target.resolved.Get(),W,H);
        UINT missed=0,fallback=0,empty=0,changed=0,count=0;
        std::ofstream out(name,std::ios::binary);
        for(UINT i=0;i<W*H;++i){
            const UINT n=((pixels[i]>>24)*8+127)/255;
            if(n){
                UINT record[]={i|(n<<24),pixels[i]|0xff000000u};
                out.write(reinterpret_cast<char*>(record),8);
            }
            auto lane=[&](UINT k){return (((flags[i]>>k)&255)*8+127)/255;};
            missed+=lane(0);fallback+=lane(8);empty+=lane(16);changed+=lane(24);
            count+=n;
        }
        need(bool(out),"mesh evidence");
        if(surface)printf("guarded,%u,%u,%u,%u,%u,%u,%u\n",f.scale,f.tick,missed,fallback,empty,changed,count+empty);
        else printf("indexed,%u,%u,%u\n",f.scale,f.tick,missed);
    }
};
