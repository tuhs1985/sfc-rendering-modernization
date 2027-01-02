#pragma once
static ComPtr<ID3D11Texture2D> marked(ID3D11Device* d,UINT w,UINT h,UINT alt,bool msaa,bool bgra){
    std::vector<uint32_t> data(w*h);
    for(UINT y=0;y<h;++y)for(UINT x=0;x<w;++x){
        UINT r=(x*3+y+alt*91)&255,g=(y*5+alt*61)&255,b=((x^y)+alt*37)&255;
        if(y<32)r=g=b=x%256;
        if(y>=32&&y<64){r=(x<w/3)*255;g=(x>=w/3&&x<2*w/3)*255;b=(x>=2*w/3)*255;}
        if(x+1==w||y+1==h){r=7;g=11;b=13;}
        if(x>=73&&x<91&&y>=117&&y<135&&x-73<=(y-117)/2){r=g=b=255;}
        if(bgra)std::swap(r,b);
        data[y*w+x]=r|(g<<8)|(b<<16)|0xff000000u;
    }
    D3D11_TEXTURE2D_DESC desc{};
    desc.Width=w;desc.Height=h;desc.MipLevels=desc.ArraySize=desc.SampleDesc.Count=1;
    desc.Format=bgra?DXGI_FORMAT_B8G8R8A8_UNORM:DXGI_FORMAT_R8G8B8A8_UNORM;
    desc.BindFlags=D3D11_BIND_RENDER_TARGET|D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA src{data.data(),w*4,0};
    ComPtr<ID3D11Texture2D> result;
    if(msaa){
        desc.SampleDesc.Count=4;
        if(FAILED(d->CreateTexture2D(&desc,nullptr,&result)))return {};
        ComPtr<ID3D11RenderTargetView> rtv;
        if(FAILED(d->CreateRenderTargetView(result.Get(),nullptr,&rtv)))return {};
        ComPtr<ID3D11DeviceContext> context;
        d->GetImmediateContext(&context);
        const float color[4]={alt?1.f:0.f,0.f,alt?0.f:1.f,1.f};
        context->ClearRenderTargetView(rtv.Get(),color);
    }else if(FAILED(d->CreateTexture2D(&desc,&src,&result)))return {};
    return result;
}
