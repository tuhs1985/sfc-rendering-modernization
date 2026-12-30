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
    sfc_ue_capture::Generation fleet;
    p=first;p.flags=sfc_ue_export::Cohort;
    need(fleet.describe(p),"Cohort init");
    const auto full=p;
    p.height=940;p.width=1880;p.viewport_x=20;
    need(fleet.describe(p)&&sfc_ue_capture::same_resources(full,p),"Viewport retired full-size resources");
    p.height=980;p.viewport_y=50;
    need(fleet.describe(p)&&sfc_ue_capture::same_resources(full,p),"KCL resize retired full-size resources");
    p.viewport_y=0;p.width=1920;p.height=1080;p.viewport_x=0;
    need(fleet.describe(p)&&sfc_ue_capture::same_resources(full,p),"UI hide retired full-size resources");
    p.identity.target++;
    need(fleet.describe(p)&&sfc_ue_capture::advances(p,full),"Real target change retained resources");
    for(unsigned scale:{100u,125u,150u,200u}){
        const double w=(1879*scale+99)/100,h=(979*scale+99)/100;
        const double W=1920*scale/100,H=1080*scale/100;
        double m[4][4]={{-2,2,7,2},{2,-2,9,2},{0,0,1,2},{0,0,0,0}};
        sfc_ue_capture::fit_projection(m,w/W,h/H);
        need(m[0][0]==-2&&m[0][1]==2&&m[1][2]==9&&m[1][3]==2,"Clip origin or depth changed");
        need(std::abs((m[1][0]+2)*W/4-w)<1e-9&&std::abs((2-m[1][1])*H/4-h)<1e-9,"Crop moved pixels");
    }
    std::puts("PASS shrink/expand/restore/origin-only, independent epochs and stale native/resource rejection");return 0;
}catch(const std::exception& error){std::fprintf(stderr,"%s\n",error.what());return 1;}}
