#pragma once
// Scope is one known triangle-list stream and one attachment generation.
// The caller must restart on state/target loss, provide a unique token for
// each accepted range and validate the independent execution counters.
// Never emit the vertex, source pointer, buffer contents or lookup key.
#include <cstdint>
#include <cstring>
namespace sfc_match {
using U=std::uint32_t;
struct Corner {U word[8];};
static_assert(sizeof(Corner)==32);
constexpr U MaxTriangles=10922,Buckets=32768;
struct Summary {U sequence,calls,draws,spans,corners;};
class Ledger {
    struct Tri {Corner v[3];U owner;};
    Tri expected[MaxTriangles]{};
    U slot[Buckets]{};
    U length=0,remaining=0,awaiting=0,prior=0;
    bool failed=false,active=false;
    bool fail(){failed=true;return false;}
    // Lookup acceleration only. The result always depends on all 96 bytes.
    bool unique(const Tri& t){
        U key=0;
        for(auto& c:t.v)for(auto x:c.word)key=(key^x)*16777619u;
        key=(key^(key>>16))&(Buckets-1);
        for(U n=0;n<64;++n){
            auto& index=slot[(key+n)&(Buckets-1)];
            if(!index){index=length+1;return true;}
            const auto& other=expected[index-1];
            if(!std::memcmp(t.v,other.v,sizeof(t.v)))return other.owner==t.owner;
        }
        return false;
    }
public:
    Summary result{};
    bool begin(U scene){
        if(!scene||scene<=result.sequence||active)return fail();
        std::memset(slot,0,sizeof(slot));
        length=remaining=awaiting=prior=0;
        result={scene,0,0,0,0};
        failed=false;
        active=true;
        return true;
    }
    // Optional per-triangle tokens account for the interior of mixed calls.
    bool accept(U call,U owner,const void* data,U vertices,const unsigned short* index,U n,
                const U* perTriangle=nullptr){
        if(failed||!active||awaiting||remaining||!call||call!=result.calls+1||
           !owner||!data||!vertices||vertices>216||!index||!n||n>216||n%3||
           length>MaxTriangles-n/3)return fail();
        auto raw=static_cast<const unsigned char*>(data);
        for(U i=0;i<n;i+=3){
            auto& t=expected[length];
            t.owner=perTriangle?perTriangle[i/3]:owner;
            if(!t.owner)return fail();
            for(U j=0;j<3;++j){
                const U v=index[i+j];
                if(v>=vertices)return fail();
                std::memcpy(&t.v[j],raw+v*sizeof(Corner),sizeof(Corner));
            }
            if(!unique(t))return fail();
            ++length;
        }
        awaiting=call;
        return true;
    }
    bool returned(U call,bool success){
        if(!active||failed||!call||awaiting!=call||!success)return fail();
        awaiting=0;
        ++result.calls;
        return true;
    }
    U beginRange(U n){
        if(!active||failed||remaining||!n||n%3||n>MaxTriangles*3-result.corners){
            fail();return 0;
        }
        remaining=n;prior=0;
        return ++result.draws;
    }
    bool corner(const Corner& actual){
        if(!active||failed||!remaining||result.corners>=length*3)return fail();
        const U k=result.corners;
        const auto& t=expected[k/3];
        if(std::memcmp(&t.v[k%3],&actual,sizeof(Corner)))return fail();
        if(prior!=t.owner){prior=t.owner;++result.spans;}
        --remaining;++result.corners;
        return true;
    }
    bool end(){
        if(!active)return fail();
        active=false;
        return !failed&&!awaiting&&!remaining&&length&&result.corners==3*length;
    }
};
} // namespace sfc_match
