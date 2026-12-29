// Private inspector GPU adapter. The player owns the visibility and colour
// lookup shaders. This side supplies one mesh, one owner and linear UE depth.
#pragma once
struct InspectorCoveragePass {
    ship_interior::Pass smoothing;
    struct Transform {float clip[16];UINT slot=1,padding[3]{};};
    struct Frame {UINT owner=1,w,h,scale=100; float viewport[4];};
    struct Owners {UINT ids[256]{1};float pitch,farDepth,numerator;UINT pad=0;};
    struct View {
        uint64_t epoch{};
        ComPtr<ID3D11ShaderResourceView> depth;
    } views[3];
    struct Mapping {
        const void* ptr;
        ~Mapping(){if(ptr)UnmapViewOfFile(ptr);}
    };
    ComPtr<ID3D11Buffer> vb,ib,transform,frame,owners;
    ComPtr<ID3D11VertexShader> project,full;
    ComPtr<ID3D11PixelShader> resolve;
    ComPtr<ID3D11InputLayout> input;
    ComPtr<ID3D11RasterizerState> raster;
    ComPtr<ID3D11Texture2D> multi;
    ComPtr<ID3D11RenderTargetView> target;
    ComPtr<ID3D11DepthStencilView> zTarget;
    ComPtr<ID3D11ShaderResourceView> zSamples;
    unsigned generation{},vertices{},indices{},width{},height{};

    HRESULT init(ID3D11Device* device){
        static constexpr char screen[]=R"(
            float4 Full(uint i:SV_VertexID):SV_Position{
                return float4(i==1?3:-1,i==2?-3:1,0,1);
            })";
        auto compile=[](const char* text,const char* entry,const char* profile,ID3DBlob** blob){
            const D3D_SHADER_MACRO defines[]={{"SFC_INSPECTOR","1"},{nullptr,nullptr}};
            return D3DCompile(text,strlen(text),nullptr,defines,nullptr,entry,profile,
                               D3DCOMPILE_ENABLE_STRICTNESS,0,blob,nullptr);
        };
        ComPtr<ID3DBlob> model,vs,ps;
        REQUIRE(compile(ship_triangle::visibilityShader,"Project","vs_4_1",&model));
        REQUIRE(compile(screen,"Full","vs_4_1",&vs));
        REQUIRE(compile(ship_triangle::resolveShader,"Resolve","ps_4_1",&ps));
        REQUIRE(device->CreateVertexShader(model->GetBufferPointer(),model->GetBufferSize(),nullptr,&project));
        REQUIRE(device->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),nullptr,&full));
        REQUIRE(device->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&resolve));
        D3D11_INPUT_ELEMENT_DESC element{"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
        REQUIRE(device->CreateInputLayout(&element,1,model->GetBufferPointer(),model->GetBufferSize(),&input));
        D3D11_RASTERIZER_DESC rs{};rs.FillMode=D3D11_FILL_SOLID;rs.CullMode=D3D11_CULL_NONE;
        rs.DepthClipEnable=rs.MultisampleEnable=TRUE;
        REQUIRE(device->CreateRasterizerState(&rs,&raster));
        D3D11_BUFFER_DESC b{};b.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        b.ByteWidth=sizeof(Transform);REQUIRE(device->CreateBuffer(&b,nullptr,&transform));
        b.ByteWidth=sizeof(Frame);REQUIRE(device->CreateBuffer(&b,nullptr,&frame));
        b.ByteWidth=sizeof(Owners);REQUIRE(device->CreateBuffer(&b,nullptr,&owners));
        return S_OK;
    }
    HRESULT resize(ID3D11Device* device,UINT w,UINT h){
        if(width==w&&height==h)return S_OK;
        D3D11_TEXTURE2D_DESC d{};d.Width=w;d.Height=h;d.MipLevels=d.ArraySize=1;
        d.Format=DXGI_FORMAT_B8G8R8A8_UNORM;d.BindFlags=D3D11_BIND_RENDER_TARGET;d.SampleDesc.Count=8;
        REQUIRE(device->CreateTexture2D(&d,nullptr,multi.ReleaseAndGetAddressOf()));
        REQUIRE(device->CreateRenderTargetView(multi.Get(),nullptr,target.ReleaseAndGetAddressOf()));
        d.Format=DXGI_FORMAT_R32_TYPELESS;d.BindFlags=D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE;
        ComPtr<ID3D11Texture2D> z;
        REQUIRE(device->CreateTexture2D(&d,nullptr,&z));
        D3D11_DEPTH_STENCIL_VIEW_DESC ds{};ds.Format=DXGI_FORMAT_D32_FLOAT;
        ds.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
        REQUIRE(device->CreateDepthStencilView(z.Get(),&ds,zTarget.ReleaseAndGetAddressOf()));
        D3D11_SHADER_RESOURCE_VIEW_DESC sr{};sr.Format=DXGI_FORMAT_R32_FLOAT;
        sr.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
        REQUIRE(device->CreateShaderResourceView(z.Get(),&sr,zSamples.ReleaseAndGetAddressOf()));
        width=w;height=h;
        return S_OK;
    }
    HRESULT geometry(ID3D11Device* device,HANDLE process,const Coverage& e){
        if(generation==e.generation)return vertices==e.vertices&&indices==e.indices?S_OK:E_INVALIDARG;
        uint64_t bytes=12ull*e.vertices+4ull*e.indices;
        if(!e.vertices||!e.indices||e.indices%3||bytes>INT32_MAX)return E_INVALIDARG;
        Handle handle;
        if(!handle.from(process,e.mesh))return HRESULT_FROM_WIN32(GetLastError());
        Mapping map{MapViewOfFile(handle.h,FILE_MAP_READ,0,0,SIZE_T(bytes))};
        if(!map.ptr)return HRESULT_FROM_WIN32(GetLastError());
        auto p=static_cast<const float*>(map.ptr);
        auto idx=reinterpret_cast<const UINT*>(p+3*e.vertices);
        for(UINT j=0;j<3*e.vertices;j++)if(!std::isfinite(p[j]))return E_INVALIDARG;
        for(UINT j=0;j<e.indices;j++)if(idx[j]>=e.vertices)return E_INVALIDARG;
        D3D11_BUFFER_DESC desc{};desc.Usage=D3D11_USAGE_IMMUTABLE;
        desc.BindFlags=D3D11_BIND_VERTEX_BUFFER;desc.ByteWidth=12*e.vertices;
        D3D11_SUBRESOURCE_DATA data{p};
        REQUIRE(device->CreateBuffer(&desc,&data,vb.ReleaseAndGetAddressOf()));
        desc.BindFlags=D3D11_BIND_INDEX_BUFFER;desc.ByteWidth=4*e.indices;data.pSysMem=idx;
        REQUIRE(device->CreateBuffer(&desc,&data,ib.ReleaseAndGetAddressOf()));
        vertices=e.vertices;indices=e.indices;generation=e.generation;
        return S_OK;
    }
    HRESULT draw(ID3D11Device5* device,ID3D11DeviceContext* c,HANDLE pid,int index,
                 const Slot& s,const Coverage& e,ID3D11ShaderResourceView* colour,ID3D11Texture2D* destination,int& applied){
        if(e.generation!=s.generation||e.sequence!=s.sequence||!e.mesh||!e.depth||!e.epoch||
           !(std::isfinite(e.pitch)&&e.pitch>0&&e.farDepth==1&&std::isfinite(e.numerator)&&e.numerator<0))
            return E_INVALIDARG;
        for(float v:e.clip)if(!std::isfinite(v))return E_INVALIDARG;
        const UINT mode=(e.flags>>2)&3;
        if((e.flags&~15u)||mode>2)return E_INVALIDARG;
        const bool outline=!e.flags || (e.flags&1)!=0;
        if(outline&&!project)REQUIRE(init(device));
        if(outline)REQUIRE(resize(device,s.width,s.height));
        if(outline)REQUIRE(geometry(device,pid,e));
        auto& view=views[index];
        if(view.epoch!=e.epoch){
            Handle h;
            if(!h.from(pid,e.depth))return HRESULT_FROM_WIN32(GetLastError());
            ComPtr<ID3D11Texture2D> depth;
            REQUIRE(device->OpenSharedResource1(h.h,IID_PPV_ARGS(&depth)));
            D3D11_TEXTURE2D_DESC d{};depth->GetDesc(&d);
            if(d.Format!=DXGI_FORMAT_R32_FLOAT||d.Width!=s.width||d.Height!=s.height||
               d.SampleDesc.Count!=1||d.MipLevels!=1||d.ArraySize!=1)return E_INVALIDARG;
            REQUIRE(device->CreateShaderResourceView(depth.Get(),nullptr,view.depth.ReleaseAndGetAddressOf()));
            view.epoch=e.epoch;
        }
        applied=outline?1:0;
        auto* raw=colour;
        if(!mode)smoothing.init(device,0);
        else if(smoothing.init(device,mode)){
            auto* filtered=smoothing.apply(c,colour,view.depth.Get(),nullptr,{e.pitch,e.farDepth,e.numerator});
            if(filtered){colour=filtered;applied|=int(mode<<2);}
        }
        if(!outline){
            ComPtr<ID3D11Resource> surface;
            colour->GetResource(&surface);
            c->CopyResource(destination,surface.Get());
            return S_OK;
        }
        Transform m{};memcpy(m.clip,e.clip,sizeof(m.clip));
        // Source and output are always 1:1 here. A power-of-two addressing
        // grid keeps the 1/16 sample offsets exact when the shader divides
        // by its grid size. Otherwise reciprocal rounding can change which
        // texel wins a diagonal tie. Physical bounds still use width/height.
        constexpr UINT grid=2048;
        if(width>grid||height>grid)return E_INVALIDARG;
        Frame f{1,width,height,100,{0,0,float(grid),float(grid)}};
        Owners o{};o.pitch=e.pitch;o.farDepth=e.farDepth;o.numerator=e.numerator;
        c->UpdateSubresource(transform.Get(),0,nullptr,&m,0,0);
        c->UpdateSubresource(frame.Get(),0,nullptr,&f,0,0);
        c->UpdateSubresource(owners.Get(),0,nullptr,&o,0,0);
        D3D11_VIEWPORT viewport{0,0,float(width),float(height),0,1};
        c->RSSetViewports(1,&viewport);c->RSSetState(raster.Get());
        c->ClearDepthStencilView(zTarget.Get(),D3D11_CLEAR_DEPTH,1,0);
        c->OMSetRenderTargets(0,nullptr,zTarget.Get());
        c->IASetInputLayout(input.Get());
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        constexpr UINT stride=12,offset=0;
        c->IASetVertexBuffers(0,1,vb.GetAddressOf(),&stride,&offset);
        c->IASetIndexBuffer(ib.Get(),DXGI_FORMAT_R32_UINT,0);
        c->VSSetConstantBuffers(0,1,transform.GetAddressOf());
        c->VSSetShader(project.Get(),nullptr,0);c->PSSetShader(nullptr,nullptr,0);
        c->DrawIndexed(indices,0,0);
        const float clear[4]{0,0,0,1};
        c->ClearRenderTargetView(target.Get(),clear);
        c->OMSetRenderTargets(1,target.GetAddressOf(),nullptr);
        c->IASetInputLayout(nullptr);c->VSSetShader(full.Get(),nullptr,0);
        c->PSSetShader(resolve.Get(),nullptr,0);
        ID3D11Buffer* settings[]={frame.Get(),owners.Get()};
        c->PSSetConstantBuffers(0,2,settings);
        ID3D11ShaderResourceView* inputs[]={colour,view.depth.Get(),nullptr,nullptr,zSamples.Get(),
            (e.flags&2)&&mode==1&&colour!=raw?raw:nullptr};
        c->PSSetShaderResources(0,6,inputs);
        c->Draw(3,0);
        ID3D11ShaderResourceView* none[6]{};
        c->PSSetShaderResources(0,6,none);c->OMSetRenderTargets(0,nullptr,nullptr);
        c->ResolveSubresource(destination,0,multi.Get(),0,DXGI_FORMAT_B8G8R8A8_UNORM);
        return S_OK;
    }
};
