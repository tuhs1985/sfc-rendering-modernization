#pragma once

namespace sfc_ue_damage {
enum class MaterialUpdate { Unchanged, WeightsOnly, Bind };

// One owner's materials hold all three levels. BindOwnerMaterials clears the
// previous family on creation, layout changes and appearance refreshes.
constexpr MaterialUpdate material_update(int previousFamily,unsigned previousGeneration,int previousTier,
                                         int family,unsigned generation,int tier){
    if(previousFamily!=family||previousGeneration!=generation)
        return family>=0?MaterialUpdate::Bind:MaterialUpdate::WeightsOnly;
    return previousTier==tier?MaterialUpdate::Unchanged:MaterialUpdate::WeightsOnly;
}

template<class Texture>
struct LevelTextures {
    Texture* image;
    Texture* emission;
    Texture* roughness;
};

// These pointers live only for one synchronous owner update. Plane zero is
// also the test for a prepared sheet. Ordinary layouts retain the originals.
template<class Texture,class Library,class Key>
void resolve_levels(LevelTextures<Texture> (&levels)[3],Library& source,const Key& layout,
                    bool surfaceBound,int family){
    auto* first=surfaceBound&&family==0?source.DamageLookup(layout,0):nullptr;
    for(int i=0;i<3;++i){
        if(first){
            levels[i]={i?source.DamageLookup(layout,3*i):first,
                       source.DamageLookup(layout,3*i+1),source.DamageLookup(layout,3*i+2)};
        }else{
            const int index=family*3+i;
            levels[i]={source.DamageTexture(index),source.DamageTexture(index,true),
                       source.DamageRoughnessTexture(index)};
        }
    }
}
}
