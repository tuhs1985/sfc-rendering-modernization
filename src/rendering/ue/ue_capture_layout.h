#pragma once
// Existing private export fields: allocation lifetime is not native target lifetime.
#include "ue_export_channel.h"
#include <limits>
namespace sfc_ue_capture {
inline uint32_t raw_width(const sfc_ue_export::Packet& p){
    return (p.flags&sfc_ue_export::Cohort)?p.target_width:p.width;
}
inline uint32_t raw_height(const sfc_ue_export::Packet& p){
    return (p.flags&sfc_ue_export::Cohort)?p.target_height:p.height;
}
// Postmultiply a UE row-vector projection so its original pixel centers
// occupy the top-left active rectangle. Never change clip Z or W.
template<class Matrix>
void fit_projection(Matrix& m,double sx,double sy){
    for(int i=0;i<4;++i){
        m[i][0]=m[i][0]*sx+m[i][3]*(sx-1.0);
        m[i][1]=m[i][1]*sy+m[i][3]*(1.0-sy);
    }
}
inline bool same_layout(const sfc_ue_export::Packet& a,const sfc_ue_export::Packet& b){
    // Cohort resources span the physical target. Each packet still carries
    // its exact viewport for the independently validated native pose.
    const bool same_view=a.width==b.width&&a.height==b.height&&
        a.viewport_x==b.viewport_x&&a.viewport_y==b.viewport_y;
    return a.identity.session==b.identity.session&&(same_view||(a.flags&sfc_ue_export::Cohort))&&
        a.target_width==b.target_width&&a.target_height==b.target_height&&
        a.identity.device==b.identity.device&&a.identity.target==b.identity.target&&
        (a.flags&sfc_ue_export::Cohort)==(b.flags&sfc_ue_export::Cohort);
}
inline bool same_resources(const sfc_ue_export::Packet& a,const sfc_ue_export::Packet& b){
    return same_layout(a,b)&&a.resource_epoch==b.resource_epoch;
}
inline bool advances(const sfc_ue_export::Packet& next,const sfc_ue_export::Packet& old){
    const bool native_changed=next.target_width!=old.target_width||next.target_height!=old.target_height||
        next.identity.device!=old.identity.device;
    return next.identity.session==old.identity.session&&next.resource_epoch>old.resource_epoch&&
        next.identity.device>=old.identity.device&&next.identity.target>=old.identity.target&&
        (!native_changed||next.identity.target>old.identity.target);
}
struct Generation {
    sfc_ue_export::Packet last{};
    uint64_t epoch=0;
    bool describe(sfc_ue_export::Packet& packet){
        if(!epoch||!same_layout(packet,last)){
            if(epoch==(std::numeric_limits<uint64_t>::max)())return false;
            ++epoch;last=packet;
        }
        packet.resource_epoch=epoch;return true;
    }
};
}
