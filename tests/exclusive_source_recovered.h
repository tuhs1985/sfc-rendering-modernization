#pragma once
// Offline-only facade around five private, pinned reference definitions.
// The facade supplies synthetic inputs and records calls through the public
// test device. No game code, assets or process are loaded by this header.
#include "source_intake.h"
#include <functional>
#include <cstddef>

namespace recovered {
using namespace sfc_source;
using namespace sfc_source::op;
using Byte=unsigned char;
using Capture=std::function<void(const D3DTLVERTEX*,U,const WORD*,U)>;
static_assert(sizeof(void*)==4 && sizeof(D3DTLVERTEX)==32);
inline U word(const void* p){return reinterpret_cast<U>(p);}
inline void require(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}

struct Sink {
    std::vector<Event> data;
    bool put(Event e){
        if(data.size()>=8192)return false;
        data.push_back(e);return true;
    }
};

// Names below are only the minimum input interface for the recovered
// functions. They are not assumed to be the full class layout of the game.
struct tPoint3 {
    float x{},y{},z{};
    void mSet(float a,float b,float c){x=a;y=b;z=c;}
    tPoint3 operator-(tPoint3 b)const{return {x-b.x,y-b.y,z-b.z};}
    float operator*(tPoint3 b)const{return x*b.x+y*b.y+z*b.z;}
};
struct tPoint4 {float x,y,z,w;};
struct Matrix { void mTransform(tPoint4& out,const tPoint3& p){out={p.x,p.y,p.z,1};} };
struct tMaterial {
    U field_0x00{};
    struct {Byte field_0x00{},field_0x01{},field_0x02{};} field_0x04;
    float field_0x08{};
    int field_0x14{},field_0x1c{};
};
struct tPolyFaceEx {
    int field_0x00=4,field_0x04=0;
    tPoint3 field_0x08{0,0,-1};
    struct fn_006abfc0_Corner {
        int field_0x00{};
        tPoint3 field_0x04{};
        float field_0x10{},field_0x14{};
    } field_0x18[4]{{2},{0},{1},{3}};
};
struct tD3DTexInfo {void* field_04;};
struct tPolyVtx {
    U field_0x00{};
    float field_0x04{},field_0x08{},field_0x0c{},field_0x10{};
    float field_0x14[3]{},field_0x20{};
    DWORD field_0x24[1]{},specular{};
    float field_0x2c{},field_0x30{},field_0x34{},field_0x38{},field_0x3c{};
};
static_assert(offsetof(tPolyVtx,field_0x14)==20 && offsetof(tPolyVtx,field_0x34)==52);
using eTextureSelect=int;
using eMultipassTextures=int;
struct Fixture;
struct Device {
    Device* vtbl=this;
    Fixture* host{};
    HRESULT DrawIndexedPrimitive(Device*,U,U,D3DTLVERTEX*,U,WORD*,U,U);
    HRESULT DrawPrimitive(Device*,U,U,D3DTLVERTEX*,U,U){throw std::runtime_error("Unexpected points");}
    HRESULT SetTexture(Device*,int,void*);
};
struct View {
    // Only the batch is read at a fixed offset by the adapter.
    Byte reserve[BatchOffset]{};
    struct tD3DBatch {
        D3DTLVERTEX field_0000[216]{};
        WORD field_1b00[216]{};
        U field_1cb0{},field_1cb4{};
        void* field_1cb8=field_0000;
        U field_1cbc=~0u;
        Device* field_1cc0{};
        void mRealFlush();
        Batch current()const{
            return {field_1cb0,field_1cb4,word(field_1cb8),field_1cbc,word(field_1cc0)};
        }
    } field_1f4c;
    using tPolyVtx=recovered::tPolyVtx;
    tPolyVtx mVtxCache[4]{};
    tPoint3 testPoints[4]{},field_0x744[1]{};
    const tPoint3* field_0x554=testPoints;
    tMaterial testMaterial{};
    tMaterial* field_0x558=&testMaterial;
    int field_0x14[4]{};
    int field_0x1f2c[8]{};
    Matrix field_0x6b0;
    int field_0x1ebc=0,field_0x1ec0=0,field_0x1ec8=0,field_0x1ecc=0,field_0x1ed0=1;
    bool field_0x1ed8=false;
    unsigned long field_0x1ed9=255;
    int field_3c28=1,field_3c2c=0,field_3c30=1,field_3f58=0,field_3f5c=0,field_8009=1;
    Device* field_7f64{};
    void* slots[4096]{};
    Fixture* host{};
    bool noCaps=false;
    bool noFirstPass=false;
    int clip=4;
    int vfunction96(){return 3;}
    Byte mGetCaps(){return noCaps?0:0x20;}
    Byte mAlphaTestEnable(Byte){return 0;}
    int vfunction53(){return field_8009;}
    void mSetupTexture(int){}
    int fixtureLight=0;
    int mLightingEnabled(){return fixtureLight;}
    tPoint3 mCalcLightColor(tPoint3,tPoint3){require(!fixtureLight,"Unexpected fixtureLight");return {1,1,1};}
    Byte mEnableLighting(int){return 0;}
    Byte mBlendEnable(int){return 0;}
    void vfunction42(int,int){}
    void mEnableGlobalBlend(bool b){field_0x1ed8=b;}
    float mGetPolyNormalZ(){return 1;}
    int mClip(int n,U){require(n==4,"Non-quad input");return clip;}
    Byte vfunction81(int,void**,bool);
    Byte mDrawPolygonListSelectTexture(int,int,tPolyFaceEx**,Byte);
    Byte original_mDrawPolygonListSelectTexture(int,int,tPolyFaceEx**,Byte);
    Byte mDrawPolygon(int,int,int,Byte);
    Byte original_mDrawPolygon(int,int,int,Byte);
    Byte mSetCurrentTexture(int,int);
    Byte original_mSetCurrentTexture(int,int);
};
static_assert(offsetof(View,field_1f4c)==BatchOffset);
static_assert(offsetof(View::tD3DBatch,field_1b00)==IndexOffset);
static_assert(offsetof(View::tD3DBatch,field_1cb0)==CountersOffset);
static_assert(sizeof(View::tD3DBatch)==CountersOffset+sizeof(Batch));
using tView3DExt=View;
using tD3DViewMgr=View;
// The pinned selector assigns back on the two complementary branches
// of useFaceNormals. C4701 is a false positive for that definition only.
#pragma warning(push)
// The recovered 32-bit code narrows the verified fan indices to WORD,
// writes -1 to the empty sentinel and consumes one-byte flag arguments.
#pragma warning(disable:4701 4245 4244)
#include "renderer_private.inc"
#pragma warning(pop)

// These frame IDs are test tokens. They must never be interpreted as a
// measurement of the loaded client's call stack.
struct Fixture {
    View view{};
    Device driver{};
    Sink sink;
    Intake<Sink> input{sink};
    Session session{};
    IDirect3DDevice3* real=nullptr;
    Capture capture;
    HRESULT hr=S_OK;
    bool valid=true,failedTexture=false,forceTextureFailure=false,forceDrawFailure=false;
    U scene{},slot{},draws{},fans{},failures{},passes{},materials{},selected{};
    U lengths[8]{};
    void record(bool accepted){valid&=accepted;}
    Frame frame(U depth,U who)const{return {session.tid,word(&view),16384-depth*128,who};}
    Batch batch()const{return view.field_1f4c.current();}
    void begin(U id,IDirect3DDevice3* device,Capture fn={}){
        real=device;capture=fn;scene=id;slot=draws=fans=failures=passes=materials=0;
        driver.host=this;
        view.host=this;
        view.field_1f4c.field_1cc0=view.field_7f64=&driver;
        session={GetCurrentThreadId(),word(&view),word(&driver),{1,1,1}};
        record(input.begin(id,session,batch()));
    }
    Byte list(U owner,const D3DTLVERTEX* quad){
        const DWORD color=quad[0].color;
        view.field_0x1ed9=color>>24;
        view.testMaterial.field_0x04={Byte(color),Byte(color>>8),Byte(color>>16)};
        for(U k=0;k<4;++k){
            require(quad[k].color==color&&quad[k].rhw==1,"Unexpected quad input");
            view.testPoints[k]={quad[k].sx,quad[k].sy,quad[k].sz};
            view.mVtxCache[k]={};
        }
        tPolyFaceEx face;
        void* a[]={&face};
        Link link{scene,slot++,session.manager,1,{owner,1,word(a),0,1,0,1,0},Primary,{1,word(a),1}};
        const auto f=frame(1,1);
        record(input.enter(link,f,batch()));
        const Byte outcome=view.vfunction81(1,a,true);
        record(input.leave(f,outcome,batch()));
        return outcome;
    }
    void drain(){if(view.field_1f4c.field_1cb0)view.field_1f4c.mRealFlush();}
    HRESULT issue(U j,const D3DTLVERTEX* quad,U offset,U count,bool alternate){
        require(real&&j<6&&count&&offset+count<=(j?6u:12u)&&!(offset%6)&&!(count%6),"Bad input slice");
        const U before=draws;
        for(U i=offset;i<offset+count;i+=6){
            const U owner=j?j+2:(((i!=0)!=alternate)?2:1);
            require(list(owner,quad+4*(i/6))==1,"Unsuccessful recovered traversal");
        }
        drain();
        require(draws==before+1&&valid&&!failedTexture&&!failures,"Unaccounted call");
        return hr;
    }
    bool complete(){
        drain();
        record(input.end(session.state,batch()));
        return valid&&!failedTexture&&!failures;
    }
    void end(){require(complete(),"Rejected reference stream");}
    void save(){
        std::ofstream log("producer.bin",std::ios::binary);
        log.write(reinterpret_cast<const char*>(sink.data.data()),sink.data.size()*sizeof(Event));
        log.close();
        require(bool(log),"Cannot save reference receipts");
    }
};

inline Byte View::mDrawPolygonListSelectTexture(int choice,int count,tPolyFaceEx** faces,Byte normals){
    auto& h=*host;
    ++h.passes;
    h.selected=choice;
    const auto f=h.frame(2,20+choice);
    h.record(h.input.select(f,{U(count),word(faces),normals},choice,h.batch()));
    // Negative control only. Exercise a failure on the first of two passes.
    auto prior=field_0x558;
    if(choice==2&&noFirstPass)field_0x558=nullptr;
    const Byte result=original_mDrawPolygonListSelectTexture(choice,count,faces,normals);
    field_0x558=prior;
    h.record(h.input.selected(f,result,h.batch()));
    return result;
}
inline Byte View::mDrawPolygon(int count,int a,int b,Byte reverse){
    auto& h=*host;
    const auto f=h.frame(3,30+h.selected);
    h.record(h.input.before(f,h.selected,count,a,b,reverse!=0,h.batch()));
    const Byte result=original_mDrawPolygon(count,a,b,reverse);
    ++h.fans;
    if(!result)++h.failures;
    h.record(h.input.after(f,result,h.batch()));
    return result;
}
inline Byte View::mSetCurrentTexture(int texture,int stage){
    const Byte result=original_mSetCurrentTexture(texture,stage);
    ++host->materials;
    if(!result)host->failedTexture=true;
    return result;
}
inline HRESULT Device::SetTexture(Device* receiver,int stage,void*){
    require(this==receiver&&!host->real&&(stage==0||stage==1),"Unexpected hardware texture change");
    return host->forceTextureFailure?E_FAIL:S_OK;
}
inline HRESULT Device::DrawIndexedPrimitive(Device* receiver,U mode,U fvf,D3DTLVERTEX* v,U n,WORD* ix,U len,U flags){
    auto& h=*host;
    const Draw d{1,word(receiver),mode,fvf,word(v),n,word(ix),len,flags};
    h.record(h.input.request(GetCurrentThreadId(),h.session.state,h.batch(),d,ix,len));
    require(h.draws<8&&len&&len<=216&&n&&n<=216,"Invalid batch");
    h.lengths[h.draws++]=len;
    if(h.capture)h.capture(v,n,ix,len);
    h.hr=h.real?h.real->DrawIndexedPrimitive(D3DPRIMITIVETYPE(mode),fvf,v,n,ix,len,flags):
                h.forceDrawFailure?E_FAIL:S_OK;
    h.record(h.input.returned(GetCurrentThreadId(),h.hr));
    return h.hr;
}

// Synthetic state and device outcomes. Exercise the actual reference
// decisions which are not reached by the 90 matched GPU images.
inline void controls(){
    D3DTLVERTEX q[4]{};
    for(U j=0;j<4;++j){
        q[j].sx=float(j&1);q[j].sy=float(j>>1);q[j].sz=.5f;q[j].rhw=1;q[j].color=0xffabcdef;
    }
    for(U k=0;k<11;++k){
        Fixture h;
        h.begin(1,nullptr);
        auto& v=h.view;
        if(!k){
            for(U i=0;i<36;++i)require(h.list(i+1,q)==1,"Failed threshold list");
            require(h.draws==1&&h.lengths[0]==210&&h.batch().triangles==2,"Equality threshold");
            require(h.complete()&&h.draws==2&&h.lengths[1]==6,"Tail batch");
        }else if(k<=3){
            v.field_8009=0;
            v.noCaps=k==1;
            v.noFirstPass=k==3;
            require(h.list(1,q)==1&&h.passes==(k==1?1u:2u)&&h.selected==1,"Recovered passes");
            require(h.complete()==(k!=3)&&h.draws==1&&h.lengths[0]==(k==2?12u:6u),"Masked pass failure");
        }else if(k==4||k==5){
            if(k==4)v.clip=2;else v.field_3c30=0;
            require(h.list(1,q)==1&&h.batch().vertices==0,"Discarded list");
            require(h.fans==k-4&&h.failures==k-4&&v.field_0x1f2c[7]==int(2*(k-4)),"Early counter");
            require(h.complete()==(k==4)&&!h.draws,"Empty and failed were confused");
        }else if(k<=8){
            require(h.list(1,q)==1,"First material");
            tD3DTexInfo info{&h};
            v.slots[0]=k==8?nullptr:&info;
            v.testMaterial.field_0x00=1;
            v.testMaterial.field_0x14=1;
            h.forceTextureFailure=k==7;
            require(h.list(2,q)==1&&h.draws==1&&h.materials==1&&h.batch().triangles==2,"Texture drain");
            require(h.complete()==(k==6)&&h.failedTexture==(k!=6)&&h.draws==2,"Unbound material");
        }else if(k==9){
            h.forceDrawFailure=true;
            require(h.list(1,q)==1&&!h.complete()&&h.draws==1&&!h.batch().vertices,"Failed device result");
        }else{
            v.field_0x1ec0=1;
            require(h.list(1,q)==1&&v.field_1f4c.field_0000[0].sx==1&&h.complete(),"Reversed winding");
            bool winding=false;
            for(auto& row:h.sink.data)if(row.kind==Piece)winding=row.p[5]==257;
            require(winding,"Missing winding");
        }
    }
}
} // namespace recovered
