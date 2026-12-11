#include "../src/rendering/ue/ue_capture_layout.h"
#include <cstdio>
#include <stdexcept>
static void need(bool value,const char* why){if(!value)throw std::runtime_error(why);}
int main(){try{
    sfc_ue_capture::Generation generation;sfc_ue_export::Packet p{};
    p.identity.session={1,2};p.identity.device=p.identity.target=3;
    p.target_width=1920;p.target_height=1080;p.viewport_x=200;p.viewport_y=30;p.width=1720;p.height=1020;
    need(generation.describe(p)&&p.resource_epoch==1,"Initial raw and native epochs must be independent");
    const auto first=p;need(generation.describe(p)&&p.resource_epoch==1,"Unchanged layout recreated resources");
    p.height-=200;need(generation.describe(p)&&p.resource_epoch==2&&sfc_ue_capture::advances(p,first),"Fleet-menu shrink rejected");
    const auto menu=p;p.viewport_x=p.viewport_y=0;p.width=1920;p.height=1080;
    need(generation.describe(p)&&p.resource_epoch==3&&sfc_ue_capture::advances(p,menu),"Hidden-UI expansion rejected");
    p=first;need(generation.describe(p)&&p.resource_epoch==4&&sfc_ue_capture::advances(p,menu),"Returning to old dimensions reused an old epoch");
    const auto restored=p;p.viewport_x=100;need(generation.describe(p)&&p.resource_epoch==5,"Origin-only layout change lost");
    need(!sfc_ue_capture::advances(restored,p),"Stale raw epoch accepted");
    auto wrong=p;wrong.identity.target=2;wrong.resource_epoch=6;
    need(!sfc_ue_capture::advances(wrong,p),"Native target rollback accepted");
    wrong=p;wrong.target_width=2560;wrong.resource_epoch=6;
    need(!sfc_ue_capture::advances(wrong,p),"Physical resize without native epoch accepted");
    wrong.identity.device=wrong.identity.target=4;
    need(sfc_ue_capture::advances(wrong,p),"Real native device/extent transition rejected");
    need(first.resource_epoch==1&&first.height==1020,"Pending layout mutated immutable prior description");
    std::puts("PASS shrink/expand/restore/origin-only, independent epochs and stale native/resource rejection");return 0;
}catch(const std::exception& error){std::fprintf(stderr,"%s\n",error.what());return 1;}}
