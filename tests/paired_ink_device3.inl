// Controlled 256x256 texture, two additive indexed draws with a scene
// rectangle between them. First run each view without the mirror.
    DDSURFACEDESC2 surface{};
    surface.dwSize=sizeof(surface);surface.dwWidth=surface.dwHeight=256;
    surface.dwFlags=DDSD_CAPS|DDSD_HEIGHT|DDSD_WIDTH|DDSD_PIXELFORMAT;
    surface.ddsCaps.dwCaps=DDSCAPS_TEXTURE|DDSCAPS_VIDEOMEMORY;
    auto& colour=surface.ddpfPixelFormat;
    colour.dwSize=sizeof(colour);colour.dwFlags=DDPF_RGB;colour.dwRGBBitCount=16;
    colour.dwRBitMask=0xf800;colour.dwGBitMask=0x7e0;colour.dwBBitMask=0x1f;
    ComPtr<IDirectDrawSurface4> sheet;
    ComPtr<IDirect3DTexture2> texture;
    check(dd->CreateSurface(&surface,&sheet,nullptr),"sheet");
    check(sheet->QueryInterface(IID_IDirect3DTexture2,reinterpret_cast<void**>(texture.GetAddressOf())),"texture");
    DDSURFACEDESC2 m{};m.dwSize=sizeof(m);
    check(sheet->Lock(nullptr,&m,DDLOCK_WAIT|DDLOCK_WRITEONLY,nullptr),"write synthetic bars");
    if(!m.lpSurface||m.lPitch<512||m.dwWidth!=256||m.dwHeight!=256)return 8;
    for(UINT y=0;y<256;++y){
        auto* row=reinterpret_cast<WORD*>(static_cast<BYTE*>(m.lpSurface)+m.lPitch*y);
        for(UINT x=0;x<256;++x)row[x]=0;
        if(y<48)for(int i=0;i<12;++i)for(int j=0;j<6;++j)row[3+(i*43+2)/4+j]=0x07e0;
    }
    check(sheet->Unlock(nullptr),"finish bars");
    const auto label=[&](int x,int y,float height){
        state(D3DRENDERSTATE_ZENABLE,FALSE);
        state(D3DRENDERSTATE_ZWRITEENABLE,TRUE);
        state(D3DRENDERSTATE_ALPHABLENDENABLE,TRUE);
        state(D3DRENDERSTATE_SRCBLEND,D3DBLEND_ONE);
        state(D3DRENDERSTATE_DESTBLEND,D3DBLEND_ONE);
        check(dev->SetTexture(0,texture.Get()),"bind sheet");
        quad(float(x),float(y),128.f,height,.2f,0xffffffff);
        check(dev->SetTexture(0,nullptr),"release sheet");
        state(D3DRENDERSTATE_ALPHABLENDENABLE,FALSE);
        state(D3DRENDERSTATE_ZENABLE,TRUE);
    };
    for(int n=0;n<24;n++){
        const int k=n%4,mode=(n/4)%3;
        const int left=(k%2?996:896)-(k>=2?20:0);
        const int top=k>=2?496:516;
        test.begin();
        D3DRECT bounds{0,0,1920,1080};
        check(view->Clear2(1,&bounds,D3DCLEAR_TARGET|D3DCLEAR_ZBUFFER,0xff18284au,1,0),"clear");
        check(dev->BeginScene(),"begin");
        label(100,80,48.f);
        // Change the surface under the label, including a saturated receiver.
        quad(800,450,400,150,.15f,mode==2?0xff60ff20:(mode==1?0xff703830:0xff000000));
        // Short strokes fit within one probe. Full-height repeating bars
        // intentionally collide with the neighbouring offset in some views.
        if(mode==0)label(left,top+16,22.f);
        else label(left,top,48.f);
        check(dev->EndScene(),"end");
        mapped([](auto line,auto dump){dump();line(0)[0]=0x07e0;});
        check(dev->BeginScene(),"sentinel");
        quad(8,8,8,8,.1f,0xff306018u);
        check(dev->EndScene(),"finish");
        if(!test.end())throw std::runtime_error("Route failed");
        mapped([](auto,auto dump){dump();});
        UINT record[25]{};
        if(!test.read(record))throw std::runtime_error("Missing mirror observation");
        out.write(reinterpret_cast<char*>(record),sizeof(record));
    }
