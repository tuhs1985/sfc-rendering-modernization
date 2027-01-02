// x86 observation and file-boundary fixture. Playback can use a captured FCA
// transform, but all visibility, timings, identities and transitions are synthetic.
#include "../tools/scene_bridge/passive_scene_source.h"
#include "../src/transport/passive_scene_view.h"
#include "../tools/ue_wrapper/exclusive/native_observation.h"
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <vector>

namespace sx = sfc_passive;
using Status = sx::Status;
using Word = std::uint32_t;
using Tick = std::uint64_t;
static void require(bool b,const char* message) {
    if (!b) throw std::runtime_error(message);
}
static sx::Key identity(Word frame) {
    const Tick start=10000000ull+frame*200000ull;
    return {{12,34,56,78},19,1,1,frame,frame,10000000,start,10200020,start+20};
}
static sx::Owner ship(Word id) {
    sx::Owner o{};
    o.id=id; o.generation=7; o.asset=1; o.revision=4; o.kind=sx::Intact;
    o.matrix[0]=o.matrix[5]=o.matrix[10]=o.matrix[15]=0x3f800000;
    o.matrix[16]=0x100;
    return o;
}
static sx::Camera camera(Word frame) {
    sx::Camera c{};
    for (unsigned i:{0u,17u}) {
        c[i]=c[i+5]=c[i+10]=c[i+15]=0x3f800000;
        c[i+16]=0x100;
    }
    const float x=float(frame);
    std::memcpy(&c[3],&x,4);
    const float width=frame>=3?1920.f:1720.f;
    const float viewport[]{1920.f-width,30,width,1020,width*.5f,510};
    std::memcpy(&c[34],viewport,sizeof(viewport));
    return c;
}

struct Run {
    std::ofstream file;
    sx::Reader receiver;
    unsigned checks=0;
    void send(const sx::Key& key,const sx::Frame* f,Status expected,Word revision=4,Word trim=0) {
        const Word size=f?Word(sizeof(*f))-trim:0;
        // Framing carries the independent coordinator's expected key, the
        // single FCA fixture's catalog revision (zero = pending) and length.
        file.write(reinterpret_cast<const char*>(&key),sizeof(key));
        file.write(reinterpret_cast<const char*>(&revision),4);
        file.write(reinterpret_cast<const char*>(&size),4);
        if (size) file.write(reinterpret_cast<const char*>(f),size);
        require(bool(file),"fixture write");
        const auto catalog=[revision](Word slot) {return slot==1 ? revision : 0u;};
        const Status status=receiver.read(key,f,size,catalog);
        std::printf("%u %s\n",++checks,sx::label(status));
        require(status==expected,"unexpected disposition");
        const bool accepted=expected==Status::Visible || expected==Status::EmptyView;
        const auto* current=receiver.current();
        require(bool(current)==accepted,"error exposed an older observation");
        if (current) require(f && !std::memcmp(current,f,sizeof(*f)),"source words changed");
    }
};

// Test-only bridge for the four synthetic outer intervals at the end of
// exclusive_component.cpp. No inference of live visibility from a wrapper.
static void replay_callbacks(Run& r,const char* path,const char* detail_path) {
    std::ifstream input(path,std::ios::binary);
    std::array<sfc_observe::Row,8> observations{};
    input.read(reinterpret_cast<char*>(observations.data()),sizeof(observations));
    require(input && input.peek()==std::char_traits<char>::eof(),"wrong observer fixture");
    // Use the actual synthetic model matrices, including the ship that arrived
    // after the registry offer. The scripted visibility labels remain independent.
    std::array<std::array<sx::Owner,2>,8> draws{};
    if(detail_path) {
        std::ifstream in(detail_path,std::ios::binary);
        sfc_observe::Detail event{};
        Word ordinal=1,submitted=0,seen=0;
        while(in.read(reinterpret_cast<char*>(&event),sizeof(event))) {
            require(ordinal<=8 && event.scene==ordinal && event.frame==ordinal-1 && !event.spare,
                    "draw journal does not match callback fixture");
            const auto& raw=observations[ordinal-1];
            require(event.tick>=raw.start && event.tick<=raw.finish,"wrong draw interval");
            if(event.kind==sfc_observe::Seal) {
                require(seen==raw.primary && !event.flags,"unconfirmed callback close");
                ++ordinal;seen=0;
            } else if(event.kind==sfc_observe::Main) {
                require(event.owner>=1 && event.owner<=2 && !event.flags && event.revision==event.owner,
                        "invalid callback owner or transform");
                auto& out=draws[ordinal-1][event.owner-1];
                require(!out.id && (ordinal==5 || (ordinal==8 && event.owner==1)),
                        "unexpected callback submission");
                out=ship(event.owner);
                std::memcpy(out.matrix.data(),event.pose.data(),sizeof(event.pose));
                ++submitted;++seen;
            }
        }
        require(in.eof() && !in.gcount() && ordinal==9 && submitted==3,"missing or truncated callback data");
    }
    sx::Source emitter;
    for (Word pass=0;pass<2;++pass) {
        for (Word i=4;i<8;++i) {
            const auto& raw=observations[i];
            require(raw.seq==i+1 && raw.frame==i && raw.epoch==2 && !raw.faults &&
                    raw.sets==1 && raw.last==raw.end && (!raw.primary || raw.draw==raw.end),
                    "missing independent camera at scene close");
            // Clock and visibility are supplied explicitly by the synthetic script.
            // Pass two withholds that visibility proof while replaying identical data.
            auto key=identity(raw.seq+4*pass);
            key.device=raw.epoch;
            key.frame=raw.frame+4*pass;
            emitter.begin(key,sx::Synthetic,1920,1080);
            emitter.camera(raw.end);
            emitter.owner(detail_path?draws[i][0]:ship(1),
                          i==4||i==7?sx::Visibility::Visible:sx::Visibility::Outside);
            emitter.owner(detail_path?draws[i][1]:ship(2),
                          i==4?sx::Visibility::Visible:sx::Visibility::Concealed);
            auto f=emitter.close(key,key.offered+100,pass==0);
            require(f.count==raw.primary && raw.owners==(i==4?2u:1u),"fixture identity diverged");
            r.send(key,&f,pass?Status::Uncertain:(f.count?Status::Visible:Status::EmptyView));
        }
    }
}

int main(int argc,char** argv) {
    if (argc<3 || argc>5) return 2;
    try {
        Run r;
        r.file.open(argv[1],std::ios::binary|std::ios::trunc);
        if (argc>=4) {
            require(std::string(argv[2])=="--callbacks","unknown fixture");
            replay_callbacks(r,argv[3],argc==5?argv[4]:nullptr);
            return 0;
        }
        sx::Source emitter;
        for (Word n=1;n<=5;++n) {
            const auto key=identity(n);
            if (n==4) { r.send(key,nullptr,Status::Missing); continue; }
            emitter.begin(key,sx::Synthetic,1920,1080);
            emitter.camera(camera(n));
            emitter.owner(ship(1),n==1||n==5?sx::Visibility::Visible:sx::Visibility::Outside);
            emitter.owner(ship(2),n==1?sx::Visibility::Visible:sx::Visibility::Concealed);
            emitter.owner(ship(3),sx::Visibility::Retired);
            auto f=emitter.close(key,key.offered+100,true);
            require(f.count==(n==1?2u:n==5?1u:0u),"visibility leak");
            require(f.camera==camera(n),"lost view during empty interval");
            r.send(key,&f,f.count?Status::Visible:Status::EmptyView);
        }
        // Reuse the actual simulator input. The original row addresses are
        // never exported to the passive consumer.
        std::ifstream rows(argv[2],std::ios::binary);
        std::array<Word,96> row{};
        unsigned count=0;
        while (rows.read(reinterpret_cast<char*>(row.data()),sizeof(row))) {
            const auto key=identity(6+count++);
            sx::Camera view{};
            std::memcpy(view.data(),&row[49],sizeof(view));
            auto hull=ship(1);
            std::memcpy(hull.matrix.data(),&row[8],sizeof(hull.matrix));
            emitter.begin(key,sx::Synthetic,1920,1080);
            emitter.camera(view);
            emitter.owner(hull,sx::Visibility::Visible);
            auto f=emitter.close(key,key.offered+5,true);
            r.send(key,&f,Status::Visible);
        }
        require(rows.eof() && !rows.gcount() && count==42,"FCA input changed");
        // Faults are independent requests, never retries with new grace.
        auto make=[&](const sx::Key& key) {
            emitter.begin(key,sx::Synthetic,1920,1080);
            emitter.camera(camera(1));
            emitter.owner(ship(1),sx::Visibility::Visible);
            return emitter.close(key,key.offered+100,true);
        };
        Word step=48;
        auto corrupt=[&](Status expected,auto change) {
            const auto key=identity(step++);
            auto f=make(key);
            change(f);
            f.checksum=sx::checksum(f);
            r.send(key,&f,expected);
        };
        auto key=identity(step++);
        auto f=make(key);
        r.send(key,&f,Status::Partial,4,1);
        corrupt(Status::VersionMismatch,[](auto& a){a.version=2;});
        corrupt(Status::VersionMismatch,[](auto& a){a.capabilities|=128;});
        corrupt(Status::Identity,[](auto& a){++a.key.session[0];});
        corrupt(Status::Identity,[](auto& a){++a.key.pid;});
        corrupt(Status::Identity,[](auto& a){++a.key.mission;});
        corrupt(Status::Identity,[](auto& a){++a.key.device;});
        corrupt(Status::Identity,[](auto& a){++a.key.frame;});
        corrupt(Status::Incomplete,[](auto& a){a.flags&=~Word(sx::Sealed);});
        corrupt(Status::Uncertain,[](auto& a){a.flags&=~Word(sx::VisibilityComplete);});
        corrupt(Status::Duplicate,[](auto& a){a.count=2;a.owners[1]=a.owners[0];});
        corrupt(Status::InvalidOwner,[](auto& a){a.owners[0].generation=0;});
        corrupt(Status::InvalidOwner,[](auto& a){a.owners[0].matrix[10]=0;});
        corrupt(Status::InvalidOwner,[](auto& a){a.owners[0].matrix[3]=0x7fc00000;});
        corrupt(Status::CameraInvalid,[](auto& a){a.camera[3]=0x7f800000;});
        corrupt(Status::CameraInvalid,[](auto& a){a.camera[17]=0;});
        corrupt(Status::CameraInvalid,[](auto& a){a.width=1600;});
        corrupt(Status::CameraInvalid,[](auto& a){a.flags&=~Word(sx::CameraInstalled);});
        corrupt(Status::Malformed,[](auto& a){a.count=0;}); // owner in unused tail
        corrupt(Status::Malformed,[](auto& a){a.missing=0;});
        corrupt(Status::Malformed,[](auto& a){a.deadline++;});
        corrupt(Status::Late,[](auto& a){a.closed=a.deadline+1;});
        corrupt(Status::CapacityExceeded,[](auto& a){a.count=sx::Capacity+1;});
        key=identity(step++);
        f=make(key);
        f.checksum^=1;
        r.send(key,&f,Status::Checksum);
        key=identity(step++); f=make(key);
        r.send(key,&f,Status::Asset,0);
        r.send(key,&f,Status::Stale); // a late definition cannot revive this interval
        key=identity(step++); f=make(key);
        r.send(key,&f,Status::Asset,5);
        key=identity(step++); f=make(key);
        r.send(key,&f,Status::Visible);
        r.send(key,&f,Status::Stale);
        require(f.deadline==key.start+333334,"steady timing");

        key=identity(step++);
        emitter.begin(key,sx::Synthetic,1920,1080);
        emitter.camera(camera(1));
        emitter.camera(camera(2));
        f=emitter.close(key,key.offered+1,true);
        r.send(key,&f,Status::CameraInvalid);
        key=identity(step++);
        emitter.begin(key,sx::Synthetic,1920,1080);
        emitter.camera(camera(1));
        emitter.owner(ship(1),sx::Visibility::Unknown);
        f=emitter.close(key,key.offered+1,true);
        r.send(key,&f,Status::Uncertain);
        key=identity(step++);
        emitter.begin(key,sx::Synthetic,1920,1080);
        emitter.camera(camera(1));
        emitter.owner(ship(1),sx::Visibility::Visible);
        emitter.owner(ship(1),sx::Visibility::Visible);
        f=emitter.close(key,key.offered+1,true);
        r.send(key,&f,Status::Duplicate);
        for (Word n:{sx::Capacity,sx::Capacity+1}) {
            key=identity(step++);
            emitter.begin(key,sx::Synthetic,1920,1080);
            emitter.camera(camera(1));
            for (Word i=1;i<=n;++i) emitter.owner(ship(i),sx::Visibility::Visible);
            f=emitter.close(key,key.offered+1,true);
            r.send(key,&f,n==sx::Capacity?Status::Visible:Status::CapacityExceeded);
        }
        key=identity(step++);
        emitter.begin(key,sx::Synthetic,1920,1080);
        emitter.camera(camera(3));
        emitter.pause(true);
        f=emitter.close(key,key.offered+1,true);
        r.send(key,&f,Status::EmptyView);
        require((f.flags&sx::Paused) && !(f.missing&sx::PauseState) &&
                f.deadline==key.start+333334,"pause or resize renewed grace");
        key=identity(step++);
        key.device=2;
        f=make(key);
        r.send(key,&f,Status::Visible);
        require(f.deadline==key.start+333334,"device reset renewed grace");
        key=identity(step++); f=make(key);
        r.send(key,&f,Status::Stale);
        key=identity(step++);
        key.mission=2; key.device=2; key.frame=1; key.firstOffer=key.offered;
        f=make(key);
        r.send(key,&f,Status::Visible);
        require(f.deadline==key.start+500000,"qualified second mission did not restart grace");
        key=identity(step++); key.device=2; f=make(key);
        r.send(key,&f,Status::Stale);
        return 0;
    } catch (const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}
