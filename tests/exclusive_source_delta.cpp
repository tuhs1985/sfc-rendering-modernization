#include "source_delta.h"
#include <vector>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <io.h>
#include <fcntl.h>

struct Store {
    std::vector<sfc_source::Event> rows;
    size_t limit=32768;
    bool put(const sfc_source::Event& row){
        if(rows.size()>=limit)return false;
        rows.push_back(row);return true;
    }
    bool finish(){return !rows.empty();}
};

int main(){
    using namespace sfc_source;
    if(_setmode(_fileno(stdin),_O_BINARY)==-1||_setmode(_fileno(stdout),_O_BINARY)==-1)return 1;
    Store store;
    Compact<Store> encoder{store};
    Event raw{};
    for(;;){
        auto bytes=std::fread(&raw,1,sizeof(raw),stdin);
        if(!bytes&&std::feof(stdin))break;
        if(bytes!=sizeof(raw)||!encoder.put(raw))return 2;
    }
    if(!encoder.finish()||encoder.finish()||encoder.put(raw))return 3;
    Store full;full.limit=1;
    Compact<Store> rejected{full};
    bool lost=false;
    for(U i=0;i<100;++i)if(!rejected.put(raw)){lost=true;break;}
    if(!lost||rejected.finish()||full.rows.size()!=1)return 4;
    if(std::fwrite(store.rows.data(),sizeof(Event),store.rows.size(),stdout)!=store.rows.size())return 5;
    return 0;
}
