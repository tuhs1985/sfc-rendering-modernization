// Hardware-independent unit checks for the box used only by the replay.
#define NOMINMAX
#include "ue_exclusive_world_bounds.h"
#include <cassert>
#include <limits>

namespace {
bool same(const RECT& a,const RECT& b){
    return a.left==b.left&&a.right==b.right&&a.top==b.top&&a.bottom==b.bottom;
}
}

int main(){
    const RECT full{200,30,1920,1050};
    float clip[16]{1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1};
    float points[]{-.5f,-.5f,.25f, .5f,.5f,.75f, 0,0,.5f};
    auto vertices=reinterpret_cast<const BYTE*>(points);
    world_lab::Bounds box;
    assert(same(box.project(clip,full),full));
    box.include(vertices,3);
    assert(same(box.project(clip,full),{626,281,1494,799}));
    assert(same(box.project(clip,{200,30,1880,1010}),{616,271,1464,769}));
    // Partial overlap, reversed Y axis and exclusive lower/right bounds.
    clip[3]=.75f;clip[7]=.625f;
    assert(same(box.project(clip,full),{1271,30,1920,481}));
    clip[3]=2;
    assert(same(box.project(clip,full),full));
    clip[3]=clip[7]=0;
    clip[11]=-.25f;
    assert(same(box.project(clip,full),full));
    clip[11]=0;
    clip[15]=-.5f;clip[14]=1;
    assert(same(box.project(clip,full),full));
    clip[15]=1;clip[14]=0;
    for(int i=3;i<16;i+=4){
        const float before=clip[i];
        clip[i]=std::numeric_limits<float>::quiet_NaN();
        assert(same(box.project(clip,full),full));
        clip[i]=std::numeric_limits<float>::infinity();
        assert(same(box.project(clip,full),full));
        clip[i]=before;
    }
    points[7]=std::numeric_limits<float>::quiet_NaN();
    box.include(vertices,3);
    assert(same(box.project(clip,full),full));
    box.include(vertices,2);
    assert(same(box.project(clip,full),{626,281,1494,799}));
    box.include(vertices,0);
    assert(same(box.project(clip,full),full));
    return 0;
}
