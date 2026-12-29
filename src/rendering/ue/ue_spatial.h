#pragma once
#include <cstdlib>
#include <initializer_list>
#include <cwchar>
#include <cstdint>
// Session immutable. Shared packet dimensions always describe native pixels.
namespace sfc_spatial {
inline unsigned percent(){
    static const unsigned scale=[](){
        wchar_t value[8]{};size_t count=0;
        if(_wgetenv_s(&count,value,8,L"SFC_UE_SHIP_SCALE")!=0)return 100u;
        for(unsigned n:{125u,150u,200u})if(count==4&&value[0]==wchar_t('0'+n/100)&&
            value[1]==wchar_t('0'+n/10%10)&&value[2]==wchar_t('0'+n%10))return n;
        return 100u;
    }();
    return scale;
}
inline unsigned extent(unsigned n){return (n*percent()+99)/100;}
inline unsigned origin(unsigned n){return n*percent()/100;}
}
