#pragma once
// Fixture input only. No lookup by model name, order or translated draw count.
namespace trial {
enum Role : unsigned {Unknown,World,Interface,NeedsWorld};
struct Span{unsigned epoch,first,count;Role role;};
struct List{unsigned indices,count;Span spans[2];};

// Decide on the entire stream before any omission. A command that reads
// discarded data is unsafe even if its destination happens to be UI-only.
inline bool eligible(const List* lists,unsigned n,unsigned epoch){
    if(!lists || !epoch || !n)return false;
    for(unsigned j=0;j<n;j++){
        const auto& l=lists[j];
        if(!l.count||l.count>2)return false;
        unsigned first=0;
        for(unsigned i=0;i<l.count;i++){
            const auto& s=l.spans[i];
            if(s.epoch!=epoch || s.first!=first || !s.count || s.count%3 ||
               s.count>l.indices-first || (s.role!=World&&s.role!=Interface))return false;
            first+=s.count;
        }
        if(first!=l.indices)return false;
    }
    return true;
}

template<class Draw>bool submit(const List& l,bool filter,Draw draw,unsigned& omitted){
    if(!filter)return draw(0,l.indices);
    for(unsigned i=0;i<l.count;i++){
        const auto& s=l.spans[i];
        if(s.role==World)omitted+=s.count;
        else if(!draw(s.first,s.count))return false;
    }
    return true;
}
} // namespace trial
