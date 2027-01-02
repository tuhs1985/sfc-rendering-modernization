#pragma once
// v65 diagnostic. The origin record occupies only the unused label of a
// verified non-visual pass. Never emit a pointer, filename path or vertex.
#include "native_models.h"
#include "../../scene_bridge/break_piece.h"
#include "../../scene_bridge/break_registry.h"

namespace sfc_observe {
constexpr DWORD HasOrigin=64, IndexedPrimary=5, IndexedOverlay=6, PendingGeometry=8;
constexpr DWORD SignatureVertices=65536;
struct Origin {
    DWORD vertices=0,total=0,parent=0,piece=0,first=0,pieces=0;
    std::uint64_t digest=0,child=0;
};
static_assert(sizeof(Origin)==40 && sizeof(Origin)<=sizeof(Label));
struct FragmentContext {
    DWORD child=0,manager=0;
    std::uint64_t epoch=0;
    DWORD model=0;
};

class Origins {
    // Recorder lock held. One bounded scratch buffer per observer, no disk
    // access, asset creation, waiting for textures or persistent scene writes.
    std::array<DWORD,1024*3> scratch{};
    template<class Read>
    std::uint64_t points(DWORD source,DWORD vertices,Read& read) {
        // Same FNV-1a as sfc_source_view::hash, streamed across bounded
        // reads. Use no model-sized allocation on a game's drawing thread.
        std::uint64_t digest=14695981039346656037ull;
        while (vertices) {
            const DWORD n=vertices<1024?vertices:1024;
            if (!read(source,scratch.data(),12*n)) return 0;
            for (DWORD i=0;i<3*n;++i)
                if ((scratch[i]&0x7f800000u)==0x7f800000u) return 0;
            const auto* data=reinterpret_cast<const unsigned char*>(scratch.data());
            for (DWORD i=0;i<n*12;++i) digest=(digest^data[i])*1099511628211ull;
            vertices-=n;
            source+=12*n;
        }
        return digest;
    }
    template<class Read>
    bool fingerprint(DWORD model,DWORD list,DWORD count,Origin& out,Read& read) {
        std::array<DWORD,6> a{},b{};
        if (!model || model>MAXDWORD-sizeof(a) || !list || !count || count>65536 ||
            !read(model,a.data(),sizeof(a)) || a[0]!=0x007983e8 || !a[2] ||
            a[2]>SignatureVertices || !a[3] || a[3]>MAXDWORD-a[2]*12 ||
            a[4]!=count || a[5]!=list || list>MAXDWORD-count*4) return false;
        const auto digest=points(a[3],a[2],read);
        if (!digest || points(a[3],a[2],read)!=digest ||
            !read(model,b.data(),sizeof(b)) || a!=b) return false;
        out.vertices=a[2];out.total=count;out.digest=digest;
        return true;
    }
    static void store(ModelSample& sample,const Origin& o) {
        sample.name={};
        std::memcpy(sample.name.data(),&o,sizeof(o));
        sample.bits|=HasOrigin;
    }
public:
    sfc_break::Registry children{};
    void retire(DWORD child) {
        for (auto& e:children.entries)
            if (e.live && e.pointer==child) {children.retire(child,e.epoch);return;}
    }
    template<class Read>
    void pending(Detail& d,DWORD model,DWORD list,DWORD count,Read& read) {
        Origin o{};
        if (d.kind==Main && !d.revision && !(d.flags&TornPose) &&
            fingerprint(model,list,count,o,read)) {
            d.flags|=PendingGeometry;
            d.sequence=(std::uint64_t(o.total)<<32)|o.vertices;
            d.checksum=o.digest;
        }
    }
    template<class Read>
    void alternate(ModelSample& sample,DWORD model,DWORD list,Read& read) {
        Origin o{};
        if (sample.route==KnownAlternate && (sample.bits&LinkedList) &&
            fingerprint(model,list,sample.polygons,o,read)) store(sample,o);
    }
    template<class Event,class Read>
    void indexed(ModelSample& sample,const FragmentContext& ctx,const Event& event,
                 DWORD manager,Read& read) {
        const bool overlay=event.return_address==0x0042eb34;
        if (sample.route || !ctx.child || ctx.child>MAXDWORD-0xa0 || !manager ||
            ctx.manager!=manager || event.ecx!=manager || event.arg3!=1 ||
            (!overlay && event.return_address!=0x0042ea92)) return;
        const auto* e=children.find(ctx.child,ctx.epoch);
        DWORD linked=0;
        sfc_break::Layout l{},again{};
        sfc_break::Range part{};
        if (!e || !read(ctx.child+0x9c,&linked,4) || linked!=e->visual ||
            !sfc_break::layout(linked,l,read) || ctx.model!=l.model ||
            !sfc_break::range(l,e->piece,part) || part.count!=event.arg1) return;
        DWORD list=l.polygons;
        if (overlay && (!read(l.model+0x18,&list,4) || !list ||
                        list>MAXDWORD-l.polygonCount*4)) return;
        if (list+part.first*4!=event.arg2) return;
        Origin o{};
        DWORD confirm=0;
        if (!fingerprint(l.model,l.polygons,l.polygonCount,o,read) ||
            !sfc_break::layout(linked,again,read) || again!=l ||
            !read(ctx.child+0x9c,&confirm,4) || confirm!=linked ||
            (overlay && (!read(l.model+0x18,&confirm,4) || confirm!=list))) return;
        o.parent=e->parent;o.piece=e->piece;o.first=part.first;
        o.pieces=l.pieceCount;o.child=e->epoch;
        sample.route=overlay?IndexedOverlay:IndexedPrimary;
        sample.bits|=LinkedList;
        store(sample,o);
    }
};
}
