#include "../src/transport/source_effect_light_view.h"
#include "../tools/scene_bridge/effect_lights.h"
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace sfc_source_lights;
static unsigned checks=0;
static void check(bool result){++checks;if(!result)throw std::runtime_error("source light check "+std::to_string(checks));}
int main(){
    static_assert(sizeof(Frame)==4184);
    std::vector<uint64_t> storage((16*1024*1024)/8+8);
    auto* base=reinterpret_cast<uint8_t*>((reinterpret_cast<uintptr_t>(storage.data())+63)&~uintptr_t(63));
    const std::array<uint32_t,4> session{1,2,3,4};
    constexpr size_t offset=15*1024*1024+384*1024;
    const uint32_t header[]{0x31464c53,1,16960,1,2,3,4,77,0,1,1,0,0,0,0,0};
    std::memcpy(base+offset,header,64);
    auto* cell=base+offset+64+(10%4)*4224;
    auto put32=[&](size_t at,uint32_t v){std::memcpy(base+at,&v,4);};
    auto put64=[&](size_t at,uint64_t v){std::memcpy(base+at,&v,8);};
    uint32_t guard=2;uint64_t qpc=123;std::memcpy(cell,&guard,4);std::memcpy(cell+8,&qpc,8);
    Frame f{};f.frame=10;f.manager=0x12340000;f.thread=9;f.gate=1;f.captured=123;
    for(unsigned i=0;i<4;++i)f.enables[i]=1;
    for(unsigned i=2;i<4;++i){f.records[i][0]=i==2?5:1;f.records[i][1]=f.records[i][15]=0x7fc00000;
        const float values[]{10,20,30,.5f,.25f,0,100};std::memcpy(f.records[i]+4,values,sizeof(values));}
    std::memcpy(cell+16,&f,sizeof(f));Frame result{};Light out{};
    check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Ready);
    check(result.manager==f.manager&&result.thread==9&&result.records[2][15]==0x7fc00000);
    check(light(result,2,out)==1&&out.type==5&&out.position[0]==10&&out.rgb[0]==.5f&&out.range==100);
    check(light(result,3,out)==1&&out.type==1);check(light(result,0,out)==0);check(light(result,1,out)==0);check(light(result,64,out)==0);
    for(unsigned i=0;i<3;++i){auto copy=f;copy.enables[i]=0;check(light(copy,2,out)==0);check(light(copy,3,out)==0);}
    auto copy=f;copy.gate=0;check(light(copy,2,out)==0);copy=f;copy.records[2][0]=2;check(light(copy,2,out)==0);
    for(unsigned at:{4u,7u,10u}){copy=f;copy.records[2][at]=0x7fc00000;check(light(copy,2,out)==-1);check(light(copy,3,out)==1);}
    copy=f;float negative=-1;std::memcpy(copy.records[2]+7,&negative,4);check(light(copy,2,out)==-1);
    copy=f;copy.records[2][10]=0;check(light(copy,2,out)==-1);
    copy=f;float big=1e20f;for(unsigned i=4;i<=10;++i)std::memcpy(copy.records[2]+i,&big,4);check(light(copy,2,out)==1);
    copy=f;for(auto& enabled:copy.enables)enabled=1;std::memcpy(copy.records[63],copy.records[2],64);
    check(light(copy,63,out)==1&&out.slot==63);copy.enables[62]=0;check(light(copy,63,out)==0);
    check(snapshot(nullptr,16*1024*1024,session,77,10,result)==Status::Missing);
    check(snapshot(base,offset+16959,session,77,10,result)==Status::Invalid);
    check(snapshot(base,16*1024*1024,session,0,10,result)==Status::Invalid);
    check(snapshot(base,16*1024*1024,session,77,0,result)==Status::Invalid);
    check(snapshot(base,16*1024*1024,session,78,10,result)==Status::Invalid);
    check(snapshot(base,16*1024*1024,std::array<uint32_t,4>{9,2,3,4},77,10,result)==Status::Invalid);
    check(snapshot(base,16*1024*1024,session,77,14,result)==Status::Missing);
    put32(offset+32,1);check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Stopped);put32(offset+32,0);
    const size_t c=offset+64+(10%4)*4224;
    for(uint32_t g:{0u,3u}){put32(c,g);check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Missing);}put32(c,2);
    put64(c+8,0);check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Invalid);
    put64(c+8,124);check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Invalid);put64(c+8,123);
    put64(c+32,0);check(snapshot(base,16*1024*1024,session,77,10,result)==Status::Invalid);
    // Exercise the existing producer's actual capture/publication boundary.
    // Neither a replacement wire nor a second producer is used by the reader.
    static_assert(sizeof(sfc_effect_lights::Frame)==sizeof(Frame));
    static_assert(sfc_effect_lights::Offset==Offset&&sfc_effect_lights::Bytes==Bytes);
    auto& native=*reinterpret_cast<sfc_effect_lights::Store*>(base+offset);
    sfc_effect_lights::Frame first{},second{};
    const auto nativeRead=[&](DWORD at,void* target,DWORD bytes){
        const void* source=at==f.manager+0x778?static_cast<const void*>(f.records):
            at==f.manager+0x1778?static_cast<const void*>(f.enables):static_cast<const void*>(&f.gate);
        std::memcpy(target,source,bytes);return true;
    };
    check(sfc_effect_lights::capture(native,f.manager,21,first,second,nativeRead));
    check(snapshot(base,16*1024*1024,session,77,21,result)==Status::Ready);
    check(result.frame==21&&result.manager==f.manager&&result.thread==GetCurrentThreadId()&&result.captured==first.captured&&result.captured!=0);
    check(light(result,2,out)==1&&out.position[0]==10&&out.rgb[0]==.5f&&out.range==100);
    check(snapshot(base,16*1024*1024,session,77,17,result)==Status::Missing);
    f.enables[1]=0;check(sfc_effect_lights::capture(native,f.manager,22,first,second,nativeRead));
    check(snapshot(base,16*1024*1024,session,77,22,result)==Status::Ready&&light(result,2,out)==0);
    std::cout<<"Source effect lights PASS "<<checks<<" checks\n";
}
