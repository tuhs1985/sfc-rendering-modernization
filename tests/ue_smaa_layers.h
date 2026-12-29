// Synthetic native draws after ship insertion. Inspect the actual eight samples
// independently of the production resolve and compare their exact depth.
void check_layers(Target& t,SMAA& smaa,Frame& f){
    auto& gpu=t.gpu;auto* c=gpu.c.Get();
    constexpr UINT ext[]={37,29,311,171};
    constexpr UINT w=384,h=240;
    const UINT x0=ext[0]*f.scale/100,y0=ext[1]*f.scale/100;
    const UINT nx=(ext[2]*f.scale+99)/100,ny=(ext[3]*f.scale+99)/100;
    // Make the synthetic owner boundary oblique. Include a same-owner step,
    // a hole, and a patch behind a native foreground depth of .875.
    for(UINT y=0;y<ny;++y)for(UINT x=0;x<nx;++x){
        const UINT i=x0+x+(y0+y)*f.w;
        f.ids[i]=x<y+10?1:(x<y+16&&y<ny/3)?0:2;
        f.depths[i]=x<24?.95f:x<y+86?.25f:.75f;
        f.colours[i]=!f.ids[i]?0xffff00ff:
            (f.ids[i]==1?0xff000080:f.depths[i]<.5f?0xff800000:0xff008000)|
            (((y+x/3)%13)<5?0x00707070:0);
    }
    const void* src[]={f.colours.data(),f.depths.data(),f.ids.data()};
    for(int i=0;i<3;i++){
        ComPtr<ID3D11Resource> res;f.views[i]->GetResource(&res);
        c->UpdateSubresource(res.Get(),0,nullptr,src[i],f.w*4,0);
    }
    auto* filtered=smaa.apply(gpu,f.views,true,true);
    need(filtered&&filtered!=f.views[0].Get(),"synthetic bypass");
    std::vector<UINT> output;
    verify_filter(gpu,f,filtered,output);
    ComPtr<ID3D11VertexShader> vs;
    auto code=coverage_lab::compile("Full","vs_4_1");
    check(gpu.d->CreateVertexShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&vs));
    auto ps=[&](const char* name){
        auto blob=coverage_lab::compile(name,"ps_4_1");
        ComPtr<ID3D11PixelShader> p;
        check(gpu.d->CreatePixelShader(blob->GetBufferPointer(),blob->GetBufferSize(),nullptr,&p));
        return p;
    };
    auto shield=ps("Shield"),hud=ps("Hud"),probe=ps("InspectLayers");
    ComPtr<ID3D11DepthStencilState> test;
    D3D11_DEPTH_STENCIL_DESC dd{};dd.DepthEnable=TRUE;
    dd.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ZERO;dd.DepthFunc=D3D11_COMPARISON_LESS_EQUAL;
    check(gpu.d->CreateDepthStencilState(&dd,&test));
    ComPtr<ID3D11BlendState> blend;
    D3D11_BLEND_DESC bd{};auto& b=bd.RenderTarget[0];b.BlendEnable=TRUE;
    b.BlendOp=b.BlendOpAlpha=D3D11_BLEND_OP_ADD;b.SrcBlend=D3D11_BLEND_SRC_ALPHA;
    b.DestBlend=D3D11_BLEND_INV_SRC_ALPHA;b.SrcBlendAlpha=D3D11_BLEND_ONE;
    b.DestBlendAlpha=D3D11_BLEND_ZERO;b.RenderTargetWriteMask=D3D11_COLOR_WRITE_ENABLE_ALL;
    check(gpu.d->CreateBlendState(&bd,&blend));
    auto quad=[&](ID3D11PixelShader* shader,UINT y,UINT width,UINT height){
        D3D11_VIEWPORT vp{0,float(y),float(width),float(height),0,1};c->RSSetViewports(1,&vp);
        c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        c->VSSetShader(vs.Get(),nullptr,0);c->PSSetShader(shader,nullptr,0);c->Draw(3,0);
    };
    ComPtr<ID3D11ShaderResourceView> colour,depth;
    check(gpu.d->CreateShaderResourceView(t.target.Get(),nullptr,&colour));
    D3D11_SHADER_RESOURCE_VIEW_DESC sd{};sd.Format=DXGI_FORMAT_R32_FLOAT;
    sd.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
    check(gpu.d->CreateShaderResourceView(t.z.Get(),&sd,&depth));
    auto out=gpu.texture(w*4,h*2,DXGI_FORMAT_R32G32_UINT,1,D3D11_BIND_RENDER_TARGET);
    auto stage=gpu.texture(w*4,h*2,DXGI_FORMAT_R32G32_UINT,1,0);
    ComPtr<ID3D11RenderTargetView> rt;check(gpu.d->CreateRenderTargetView(out.Get(),nullptr,&rt));
    constexpr UINT sx[]={9,7,13,5,3,1,11,15},sy[]={5,11,9,3,13,7,15,1};
    for(bool on:{false,true}){
        const auto& pixels=on?output:f.colours;
        t.draw(f,on?filtered:f.views[0].Get(),.875f,ext);
        c->ClearState();
        c->OMSetRenderTargets(1,t.rt.GetAddressOf(),t.dv.Get());
        c->OMSetDepthStencilState(test.Get(),0);
        c->OMSetBlendState(blend.Get(),nullptr,~0u);
        quad(shield.Get(),76,w,74);
        c->OMSetRenderTargets(1,t.rt.GetAddressOf(),nullptr);
        c->OMSetBlendState(nullptr,nullptr,~0u);quad(hud.Get(),104,w,8);
        c->ClearState();c->OMSetRenderTargets(1,rt.GetAddressOf(),nullptr);
        c->PSSetShaderResources(3,1,colour.GetAddressOf());c->PSSetShaderResources(5,1,depth.GetAddressOf());
        quad(probe.Get(),0,w*4,h*2);c->ClearState();c->CopyResource(stage.Get(),out.Get());
        D3D11_MAPPED_SUBRESOURCE m{};check(c->Map(stage.Get(),0,D3D11_MAP_READ,0,&m));
        UINT masked=0,shielded=0,behind=0,mixed=0;
        for(UINT y=0;y<h;++y)for(UINT x=0;x<w;++x){
            unsigned owners=0;
            for(UINT s=0;s<8;s++){
                UINT expected=clearColour;float z=.875f;
                if(x>=ext[0]&&x<ext[0]+ext[2]&&y>=ext[1]&&y<ext[1]+ext[3]){
                    const UINT a=x0+((x-ext[0])*16+sx[s])*nx/(16*ext[2]);
                    const UINT b0=y0+((y-ext[1])*16+sy[s])*ny/(16*ext[3]);
                    const UINT i=a+f.w*b0;
                    if(f.ids[i]&&f.depths[i]<=z){
                        owners|=1u<<f.ids[i];z=f.depths[i];expected=pixels[i];
                    }else ++masked;
                }
                auto* row=reinterpret_cast<UINT*>(static_cast<BYTE*>(m.pData)+(2*y+s/4)*m.RowPitch);
                auto* got=row+2*(4*x+s%4);
                need(!memcmp(&z,got,4),"sample depth changed");
                const bool ui=y>=104&&y<112;
                const bool band=!ui&&y>=76&&y<150;
                if(band&&z==.75f)++shielded;
                if(band&&z==.25f)++behind;
                for(UINT k=0;k<3;k++){
                    int ch=(expected>>(8*k))&255;
                    if(ui)ch=k==0?0:255;
                    else if(band&&z>=.5f)ch=(ch+(k<2?255:0))/2;
                    need(abs(ch-int((got[1]>>(8*k))&255))<=(band&&z>=.5f?1:0),"overlay mismatch");
                }
            }
            if(owners==6)++mixed;
        }
        c->Unmap(stage.Get(),0);
        need(masked&&shielded&&behind&&(f.scale==100||mixed),"unexercised layers");
        printf("layers,%x,%u,%u,%u,%u,%u,%u\n",gpu.d->GetFeatureLevel(),f.scale,on,masked,shielded,behind,mixed);
    }
}
