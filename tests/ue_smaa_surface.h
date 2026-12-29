// Optional two-pass GPU audit for depth-compatible colour. Visibility is
// established before resolving colour, including on overlapping hulls.
struct Surface {
    ComPtr<ID3D11VertexShader> full;
    ComPtr<ID3D11PixelShader> select,finalPass;
    ComPtr<ID3D11RenderTargetView> owner;
    ComPtr<ID3D11DepthStencilView> depth;
    ComPtr<ID3D11ShaderResourceView> idView,depthView;
    ComPtr<ID3D11Buffer> constants;
    ComPtr<ID3D11DepthStencilState> auditDepth;
    explicit Surface(Device& gpu){
        auto* d=gpu.d.Get();
        auto vs=coverage_lab::compile("Full","vs_4_1"),ps=coverage_lab::compile("GuardDisplay","ps_4_1");
        check(d->CreateVertexShader(vs->GetBufferPointer(),vs->GetBufferSize(),nullptr,&full));
        check(d->CreatePixelShader(ps->GetBufferPointer(),ps->GetBufferSize(),nullptr,&select));
        auto live=coverage_lab::compile("GuardFinal","ps_4_1");
        check(d->CreatePixelShader(live->GetBufferPointer(),live->GetBufferSize(),nullptr,&finalPass));
        // Indices 1..6 into this frame, never raw SFC owner values.
        auto i=gpu.texture(W,H,DXGI_FORMAT_R8_UINT,8,D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE);
        D3D11_DEPTH_STENCIL_DESC test{};test.DepthEnable=TRUE;
        test.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ALL;test.DepthFunc=D3D11_COMPARISON_LESS_EQUAL;
        check(d->CreateDepthStencilState(&test,&auditDepth));
        auto z=gpu.texture(W,H,DXGI_FORMAT_R32_TYPELESS,8,D3D11_BIND_DEPTH_STENCIL|D3D11_BIND_SHADER_RESOURCE);
        check(d->CreateRenderTargetView(i.Get(),nullptr,&owner));
        check(d->CreateShaderResourceView(i.Get(),nullptr,&idView));
        D3D11_DEPTH_STENCIL_VIEW_DESC dd{};dd.Format=DXGI_FORMAT_D32_FLOAT;dd.ViewDimension=D3D11_DSV_DIMENSION_TEXTURE2DMS;
        check(d->CreateDepthStencilView(z.Get(),&dd,&depth));
        D3D11_SHADER_RESOURCE_VIEW_DESC desc{};desc.Format=DXGI_FORMAT_R32_FLOAT;
        desc.ViewDimension=D3D11_SRV_DIMENSION_TEXTURE2DMS;
        check(d->CreateShaderResourceView(z.Get(),&desc,&depthView));
        std::ifstream input("projection.bin",std::ios::binary);
        float values[12]{};
        need(bool(input.read(reinterpret_cast<char*>(values),16)),"projection");
        for(int n=0;n<4;++n)need(isfinite(values[n])&&values[n]>0,"projection values");
        D3D11_BUFFER_DESC bd{};bd.ByteWidth=sizeof(values);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        D3D11_SUBRESOURCE_DATA data{values,0,0};check(d->CreateBuffer(&bd,&data,&constants));
    }
    void start(ID3D11DeviceContext* c){
        float clear[4]{};
        c->OMSetRenderTargets(1,owner.GetAddressOf(),depth.Get());
        c->ClearRenderTargetView(owner.Get(),clear);
        c->ClearDepthStencilView(depth.Get(),D3D11_CLEAR_DEPTH,1,0);
    }
    void finish(ID3D11DeviceContext* c,Target& t,ID3D11RenderTargetView** targets,bool measure){
        c->OMSetRenderTargets(measure?1:2,targets,t.dv.Get());
        // Include exact-clear depth only for counting the empty centre cases.
        if(!measure)c->OMSetDepthStencilState(auditDepth.Get(),0);
        c->IASetInputLayout(nullptr);
        c->VSSetShader(full.Get(),nullptr,0);
        c->PSSetShader(measure?finalPass.Get():select.Get(),nullptr,0);
        c->PSSetConstantBuffers(1,1,constants.GetAddressOf());
        ID3D11ShaderResourceView* inputs[]={idView.Get(),depthView.Get()};
        c->PSSetShaderResources(4,2,inputs);
        c->Draw(3,0);
    }
};
