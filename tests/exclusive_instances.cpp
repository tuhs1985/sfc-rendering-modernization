// Offline, x86 only. Never attaches to the game.
#include "../tools/scene_bridge/passive_instance_source.h"
#include "../src/transport/passive_scene_view.h"
#include <cstdio>
#include <fcntl.h>
#include <io.h>

namespace sx=sfc_passive;
namespace si=sx::instances;
using sx::Word;
using sx::Tick;
using sx::Status;
static_assert(sizeof(void*)==4);

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr,"line %d: %s\n",__LINE__,#x); return false; } } while (0)
static sx::Camera view() {
    sx::Camera v{};
    for (unsigned i:{0u,17u}) v[i]=v[i+5]=v[i+10]=v[i+15]=0x3f800000;
    const float viewport[]{200,30,1720,1020,860,510};
    std::memcpy(v.data()+34,viewport,sizeof(viewport));
    return v;
}
static sx::Owner fighter(float x,float y) {
    sx::Owner owner{8,1,7,7,sx::Intact,0,{},0};
    auto& m=owner.matrix;
    m[0]=m[5]=m[10]=m[15]=0x3f800000;
    std::memcpy(&m[3],&x,4);
    std::memcpy(&m[7],&y,4);
    return owner;
}
static sx::Key key(Word frame) {
    const Tick start=10000000ull+200000ull*frame;
    return {{1,2,3,4},42,1,1,frame,frame,10000000,start,10200000,start+100};
}
static bool legacy() {
    sx::Source src;
    sx::Reader reader;
    const auto k=key(4);
    src.begin(k,sx::Synthetic,1920,1080);
    src.camera(view());
    src.owner(fighter(-300,175),sx::Visibility::Visible);
    src.owner(fighter(-302,173),sx::Visibility::Visible);
    const auto& packet=src.close(k,k.offered,true);
    const auto state=reader.read(k,&packet,sizeof(packet),[](Word s){return s==7?7u:0u;});
    std::fprintf(stderr,"v1 two distinct positions, same fighter owner: %s\n",sx::label(state));
    CHECK(state==Status::Duplicate && !reader.current());
    return true;
}

static si::Input draw(Word number) {
    const float xy[][2]={{-300,175},{-302,173},{-298,173},{-300,172}};
    return {8,7,number+2,fighter(xy[number][0],xy[number][1]).matrix};
}
static bool controls() {
    si::Source src;
    si::Reader reader;
    si::Catalog catalog{};
    catalog[6]=8;
    Word number=0;
    si::Request request{};
    si::Packet packet{};
    auto start=[&](Word count=4) {
        request={key(++number),count,count+1,0};
        src.begin(request.key,view(),request.wrappers);
        std::array<si::Input,4> inputs{};
        for (Word i=0;i<count;++i) {inputs[i]=draw(i);src.draw(inputs[i]);}
        request.orderedHash=sfc_source_view::hash(inputs.data(),count*sizeof(si::Input));
        packet=src.close(request.key,request.key.offered,count);
    };
    auto check=[&](Status expected,bool reseal=true) {
        if (reseal) {
            packet.definitions.checksum=sx::checksum(packet.definitions);
            packet.checksum=si::seal(packet);
        }
        const auto got=reader.read(request,&packet,sizeof(packet),catalog);
        if (got!=expected) std::fprintf(stderr,"%s != %s\n",sx::label(got),sx::label(expected));
        return got==expected && bool(reader.current())==(expected==Status::Visible);
    };
    for (Word count=4;count;--count) {
        start(count);
        CHECK(check(Status::Visible,false));
        CHECK(reader.current()->definitions.count==1 && reader.current()->count==count);
    }
    CHECK(check(Status::Stale));
    start(); packet.positions[1].ordinal=2; CHECK(check(Status::Duplicate));
    start(); std::swap(packet.positions[1],packet.positions[2]); CHECK(check(Status::Duplicate));
    start(); packet.positions[3].matrix=packet.positions[0].matrix; CHECK(check(Status::Duplicate));
    start(); packet.positions[1].slot=1; CHECK(check(Status::Malformed));
    start(); packet.positions[9].ordinal=1; CHECK(check(Status::Malformed));
    start(); packet.positions[0].matrix=draw(3).matrix; CHECK(check(Status::Identity));
    start(); packet.positions[1].matrix[3]=0x7fc00000; CHECK(check(Status::InvalidOwner));
    start(); packet.positions[1].matrix[3]^=2; CHECK(check(Status::Identity));
    start(); packet.positions[1].matrix[3]^=2; CHECK(check(Status::Checksum,false));
    start(); packet.definitions.count=2; packet.definitions.owners[1]=packet.definitions.owners[0];
    CHECK(check(Status::Duplicate));
    start(); packet.scope=0; CHECK(check(Status::VersionMismatch));
    start(); packet.definitions.origin=sx::Measured; CHECK(check(Status::Uncertain));
    start(); packet.definitions.closed=packet.definitions.deadline+1; CHECK(check(Status::Late));
    start(); catalog[6]=10; CHECK(check(Status::Asset)); catalog[6]=8;
    start(); packet.count--; CHECK(check(Status::Incomplete));
    start(); packet.count=si::Limit+1; CHECK(check(Status::CapacityExceeded));
    start(); packet.wrappers++; CHECK(check(Status::Incomplete));
    start(); packet.definitions.key.mission++; CHECK(check(Status::Identity));
    start(); CHECK(check(Status::Visible));
    start(); CHECK(reader.read(request,nullptr,0,catalog)==Status::Missing && !reader.current());
    CHECK(check(Status::Stale));
    start(); CHECK(reader.read(request,&packet,sizeof(packet)-1,catalog)==Status::Partial && !reader.current());
    start(); src.begin(request.key,view(),5);
    src.draw(draw(0));
    auto split=draw(1); split.revision++;
    src.draw(split);
    packet=src.close(request.key,request.key.offered,2);
    CHECK(check(Status::Uncertain,false));
    start(); src.begin(request.key,view(),si::Limit+1);
    for (Word i=0;i<=si::Limit;++i) src.draw(draw(i%4));
    packet=src.close(request.key,request.key.offered,si::Limit+1);
    CHECK(check(Status::Uncertain,false));
    start(); CHECK(check(Status::Visible,false));
    return true;
}
template<class T> static bool read_one(T& x) {return std::fread(&x,1,sizeof(x),stdin)==sizeof(x);}
template<class T> static bool write_one(const T& x) {return std::fwrite(&x,1,sizeof(x),stdout)==sizeof(x);}
static bool replay() {
    CHECK(_setmode(_fileno(stdin),_O_BINARY)!=-1 && _setmode(_fileno(stdout),_O_BINARY)!=-1);
    Word scenes{};
    si::Catalog catalog{};
    CHECK(read_one(catalog) && read_one(scenes) && scenes && scenes<=65536);
    si::Source source;
    si::Reader reader;
    while (scenes--) {
        si::Request request{};
        Tick closed{};
        sx::Camera camera{};
        CHECK(read_one(request.key) && read_one(request.count) && read_one(request.wrappers) &&
              read_one(closed) && read_one(camera) && request.count && request.count<=si::Limit);
        std::array<si::Input,si::Limit> draws{};
        const auto length=request.count*sizeof(si::Input);
        CHECK(std::fread(draws.data(),1,length,stdin)==length);
        request.orderedHash=sfc_source_view::hash(draws.data(),length);
        source.begin(request.key,camera,request.wrappers);
        for (Word i=0;i<request.count;++i) source.draw(draws[i]);
        const auto& packet=source.close(request.key,closed,request.count);
        auto status=reader.read(request,&packet,sizeof(packet),catalog);
        const auto* accepted=reader.current();
        // Emit the exact positions after decoding. Only selected packets are
        // kept by the verifier for the separately packaged consumer.
        CHECK(write_one(request) && write_one(packet) && write_one(status));
        if (accepted) for (Word i=0;i<accepted->count;++i) {
            const auto& p=accepted->positions[i];
            const auto& o=accepted->definitions.owners[p.slot];
            CHECK(write_one(si::Input{o.id,o.revision,p.ordinal,p.matrix}));
        }
    }
    CHECK(std::fgetc(stdin)==EOF && !std::ferror(stdin) && !std::fflush(stdout));
    return true;
}
int main(int argc,char** argv) {
    if (argc!=2) return 2;
    if (std::strcmp(argv[1],"--test")==0) return legacy() && controls()?0:1;
    if (std::strcmp(argv[1],"--replay")==0) return replay()?0:1;
    return 2;
}
