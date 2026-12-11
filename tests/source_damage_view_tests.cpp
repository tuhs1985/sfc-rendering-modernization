#include "../src/transport/source_damage_view.h"
#include "../tools/scene_bridge/damage_state.h"
#include <iostream>
#include <limits>
#include <stdexcept>

static unsigned checks=0;
static void check(bool value){++checks;if(!value)throw std::runtime_error("damage check failed");}
int main(){
    using sfc_source_damage::State;
    using sfc_source_damage::interpret;
    static_assert(sizeof(State)==20);
    const float values[]{-100.f,-0.f,0.f,.12499999f,.125f,.37499997f,.375f,.62499994f,.625f,10.f};
    const int expected[]{-1,-1,-1,-1,0,0,1,1,2,2};
    for(unsigned family=0;family<3;++family){
        for(unsigned pass=0;pass<2;++pass){
            for(unsigned j=0;j<10;++j){
                const unsigned i=pass?9-j:j;
                State state{11,7,sfc_damage::bits(values[i]),family,1};
                const State before=state;int severity=99;
                check(interpret(state,11,7,severity)&&severity==expected[i]);
                check(severity==sfc_damage::severity(state.scalar));
                check(std::memcmp(&state,&before,sizeof(state))==0);
            }
        }
    }
    State good{11,7,sfc_damage::bits(.5f),2,1};
    auto reject=[&](const State& state,uint32_t owner=11,uint32_t revision=7){
        int severity=99;check(!interpret(state,owner,revision,severity));check(severity==99);
    };
    reject(good,12);reject(good,11,8);reject(good,0);reject(good,11,0);
    for(unsigned i=0;i<5;++i){auto bad=good;reinterpret_cast<uint32_t*>(&bad)[i]=0;
        if(i==2||i==3)continue;reject(bad);}
    auto bad=good;bad.family=3;reject(bad);bad=good;bad.qualified=2;reject(bad);
    for(float value:{std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),
                     std::numeric_limits<float>::quiet_NaN()}){bad=good;bad.scalar=sfc_damage::bits(value);reject(bad);}
    int severity=99;check(interpret(good,11,7,severity)&&severity==1);
    std::cout<<checks<<" source damage checks passed\n";
}
