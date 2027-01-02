#pragma once
// Offline application only. A typed test caller already knows its command
// pieces. Save the exact result without forcing a batch boundary or calling
// into the driver a second time. Never persist a pointer or vertex payload.
namespace accepted {
#pragma pack(push,4)
struct Entry {
    unsigned parts,seq,epoch,frame,command,start,count,capacity,n0,r0,n1,r1;
    LONG status;
    uint64_t first,end;
};
#pragma pack(pop)
static_assert(sizeof(Entry)==68);
struct Log {
    std::array<Entry,8192> rows{};
    unsigned filled=0,missing=0;
    void add(unsigned epoch,unsigned frame,unsigned command,const trial::List& packet,
             unsigned start,unsigned count,HRESULT hr,uint64_t first,uint64_t end){
        if(filled>=rows.size()){++missing;return;}
        auto& a=packet.spans[0];
        auto& b=packet.spans[1];
        auto& record=rows[filled];
        record={packet.count,filled+1,epoch,frame,command,start,count,packet.indices,
                a.count,a.role,b.count,b.role,hr,first,end};
        if(!packet.count||packet.count>2||a.epoch!=frame||a.first||
           (packet.count==2&&(b.epoch!=frame||b.first!=a.count)))++missing;
        ++filled;
    }
    // Outside rendering, after the HAL comparison has closed.
    void save()const{
        std::ofstream stream("accepted.bin",std::ios::binary);
        const unsigned info[2]={filled,missing};
        stream.write("SFCBAPI1",8);
        stream.write(reinterpret_cast<const char*>(info),sizeof(info));
        stream.write(reinterpret_cast<const char*>(rows.data()),filled*sizeof(Entry));
        stream.close();
        if(!stream||missing)throw std::runtime_error("Incomplete call recorder");
    }
};
inline Log returns;
} // namespace accepted
