// Exercise the UE owner's binding decision with the actual transition clock.
#include "SFCDamageUpdate.h"
#include "damage_transition.h"
#include <cstdint>
#include <cstdio>

using namespace sfc_ue_damage;

struct TestLibrary {
    int original[9]{},emission[9]{},roughness[9]{},cards[9]{};
    int reads=0;
    int* DamageTexture(int i,bool companion=false){++reads;return companion?emission+i:original+i;}
    int* DamageRoughnessTexture(int i){++reads;return roughness+i;}
    int* DamageLookup(int key,int i){++reads;return key==7?cards+i:nullptr;}
};

int main(){
    int checks=0;
    auto check=[&](bool ok){
        ++checks;
        if(!ok)std::printf("FAIL %d\n",checks);
        return ok;
    };
    using Update=MaterialUpdate;
    // BindOwnerMaterials invalidates even if the new layout has the same family and generation.
    if(!check(material_update(-1,0,INT32_MIN,0,0,-1)==Update::Bind))return 1;
    if(!check(material_update(-1,0,INT32_MIN,0,1,2)==Update::Bind))return 1;
    if(!check(material_update(0,1,2,0,1,2)==Update::Unchanged))return 1;
    if(!check(material_update(0,1,2,0,2,2)==Update::Bind))return 1;
    if(!check(material_update(0,1,2,1,1,2)==Update::Bind))return 1;
    if(!check(material_update(1,2,0,2,3,1)==Update::Bind))return 1;
    if(!check(material_update(0,1,1,-1,1,-1)==Update::WeightsOnly))return 1;
    if(!check(material_update(-1,1,-1,-1,2,-1)==Update::WeightsOnly))return 1;
    if(!check(material_update(-1,1,-1,0,1,1)==Update::Bind))return 1;
    // All levels, including clean, are already available to a bound owner.
    for(int family=0;family<3;++family){
        for(int tier=-1;tier<3;++tier)for(int next=-1;next<3;++next){
            if(!check(material_update(family,1,tier,family,1,next)==
                      (tier==next?Update::Unchanged:Update::WeightsOnly)))return 1;
        }
    }
    // Resolve one set for the owner, even on a hull with many material slots.
    TestLibrary library;
    LevelTextures<int> textures[3];
    for(int family=0;family<3;++family)for(bool bound:{false,true})for(int key:{0,7}){
        library.reads=0;
        resolve_levels(textures,library,key,bound,family);
        const bool sheets=family==0&&bound&&key==7;
        if(!check(library.reads==9+int(family==0&&bound&&!sheets)))return 1;
        for(int level=0;level<3;++level){
            const auto& t=textures[level];
            const int i=family*3+level;
            if(!check(t.image==(sheets?library.cards+3*level:library.original+i)))return 1;
            if(!check(t.emission==(sheets?library.cards+3*level+1:library.emission+i)))return 1;
            if(!check(t.roughness==(sheets?library.cards+3*level+2:library.roughness+i)))return 1;
        }
    }
    Transition actual,reference;
    int previous=-1;
    double now=0;
    for(int tier:{0,1,2,2,1,0,-1,-1,2,-1}){
        now+=.06;
        if(material_update(0,1,previous,0,1,tier)!=Update::Unchanged)actual.target(tier,now);
        if(previous!=tier)reference.target(tier,now);
        actual.advance(now+.02);reference.advance(now+.02);
        if(!check(actual.weights==reference.weights&&actual.began==reference.began))return 1;
        previous=tier;
    }
    std::printf("PASS %d damage binding checks\n",checks);
    return 0;
}
