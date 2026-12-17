#pragma once
#include <algorithm>
#include <array>
#include <cmath>

namespace sfc_ue_damage_projection {
struct Normal { bool valid=false; std::array<double,3> value{}; };
// Source-space geometry can be much smaller than UE's normalization epsilon.
// Double cross products and maximum-component rescaling avoid a size-dependent
// cutoff and intermediate squared-length overflow. Only actual zero/nonfinite
// faces are unqualified; source data and smooth lighting normals stay unchanged.
inline Normal normal(const std::array<double,3>& p0,const std::array<double,3>& p1,
                     const std::array<double,3>& p2) noexcept {
    std::array<double,3> a{},b{},n{};
    for(int i=0;i<3;++i){a[i]=p1[i]-p0[i];b[i]=p2[i]-p0[i];}
    n={a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
    const double peak=std::max({std::abs(n[0]),std::abs(n[1]),std::abs(n[2])});
    if(!(peak>0)||!std::isfinite(peak))return {};
    for(auto& v:n)v/=peak;
    const double length=std::sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);
    if(!(length>0)||!std::isfinite(length))return {};
    for(auto& v:n)v/=length;
    return {true,n};
}
}
