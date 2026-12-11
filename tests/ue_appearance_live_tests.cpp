#include "../src/rendering/ue/ue_appearance_live.h"
#include <array>
#include <cassert>
#include <iostream>
int main(){
    namespace L=sfc_appearance_live;
    std::array<unsigned char,L::SlotBytes> slot{};
    const char text[]="{\"value\":1}";
    auto put=[&](int offset,unsigned value){std::memcpy(slot.data()+offset,&value,4);};
    put(0,2);put(4,sizeof(text)-1);std::memcpy(slot.data()+L::Payload,text,sizeof(text)-1);
    put(8,L::hash(slot.data()+L::Payload,sizeof(text)-1));
    assert(L::valid_slot(slot.data(),1));
    put(0,3);assert(!L::valid_slot(slot.data(),1));
    put(0,2);assert(!L::valid_slot(slot.data(),2));
    put(4,L::Limit+1);assert(!L::valid_slot(slot.data(),1));
    put(4,sizeof(text)-1);slot[L::Payload]^=1;assert(!L::valid_slot(slot.data(),1));
    std::cout<<"UE appearance wire PASS 5 checks\n";
}
