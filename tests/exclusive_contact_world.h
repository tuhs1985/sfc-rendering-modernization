#pragma once
// Included in the x86 control only. Local fields, no game or desktop input.
static U localClip[]={0,0,1920,1080};
static unsigned char localMask[]={0,1,2,3,4,5,6,7,8,9,10,255};
static U clipWord(){return g_contact_channel.world()?addr(localClip):7;}
static U maskWord(){return g_contact_channel.world()?addr(localMask):11;}

static void checkSamples(){
    struct Sink {
        U seen=0;
        sfc_source::Event row[40]{};
        void emit(sfc_source::Event e){check(seen<40);row[seen++]=e;}
    } sink;
    using namespace sfc_contact;
    Samples<Sink,decltype(&safe_copy)> s(sink,safe_copy);
    U data[]={addr(localClip),0x321,14,17,4096,0x02000000u,3,4,addr(localMask)};
    U points[3][8]={{0x40a00000,0,0,0x3f800000,0xff101010,123,0,0},
                    {0x41a00000,0,0,0x3f800000,0xff202020,124,0x3f800000,0},
                    {0x41a00000,0x41200000,0,0x3f800000,0xff303030,125,0,0x3f800000}};
    unsigned short ix[]={2,0,1};
    op::Draw line{5,1,2,0x1c4,addr(points),2,0,0,12};
    op::Draw mesh{1,1,4,0x1c4,addr(points),3,addr(ix),3,28};
    s.begin(false,1);s.placed();s.range(0,9);s.geometry(line,1,true);s.ink(data);
    check(!sink.seen);
    s.begin(true,2);s.range(0,9);s.geometry(line,1,true);
    check(sink.seen==4&&sink.row[0].kind==WorldStart&&sink.row[1].kind==WorldDraw);
    check(sink.row[2].kind==WorldPoint&&sink.row[2].p[1]==points[0][0]&&
          sink.row[3].p[4]==points[1][4]&&!sink.row[3].p[5]&&!sink.row[3].p[6]);
    s.ink(data);check(sink.seen==4);
    s.placed();s.ink(data);
    check(sink.seen==5&&sink.row[4].kind==WorldLetter&&!sink.row[4].p[0]&&
          sink.row[4].p[1]==data[1]&&sink.row[4].p[4]==1920&&sink.row[4].p[5]==1080);
    s.range(0,10);s.geometry(mesh,2,true);
    check(sink.seen==9&&sink.row[5].p[2]==3&&sink.row[6].p[0]==2&&
          sink.row[6].p[7]==0x3f800000&&sink.row[7].p[0]==0&&sink.row[8].p[0]==1);
    s.range(0,10);s.range(256,10);s.geometry(mesh,3,true);
    s.range(0,11);s.range(0,12);s.geometry(mesh,4,true);
    check(sink.seen==9);
    s.range(0,10);s.geometry(mesh,5,false);check(sink.row[9].p[3]==1);
    ix[0]=3;s.range(0,10);s.geometry(mesh,6,true);check(sink.row[10].p[3]==4);
    ix[0]=2;points[2][0]=0x7f800000;s.range(0,10);s.geometry(mesh,7,true);
    check(sink.row[11].p[3]==5);
    data[8]=7;s.ink(data);check(sink.row[12].p[0]==4);
    data[0]=0;s.ink(data);check(sink.row[13].p[0]==3);
    data[7]=512;s.ink(data);check(sink.row[14].p[0]==2);
    s.end();s.ink(data);s.range(0,10);s.geometry(mesh,8,true);check(sink.seen==15);
    // CONTACT-001's grid began at 456. A uniform schedule ran out
    // at 1596, before any of these three effects.
    struct Calendar {
        U routine=0,events=0,next=0;
        void emit(sfc_source::Event e){
            if(e.kind!=WorldStart)return;
            check(e.p[0]==routine+events+next+1&&e.p[0]<=96);
            if(e.p[3]==1)++routine;
            else if(e.p[3]==2){check(e.p[1]>=10&&e.p[1]<=12);++events;}
            else {check(e.p[3]==3);++next;}
        }
    } calendar;
    Samples<Calendar,decltype(&safe_copy)> late(calendar,safe_copy);
    for(U seq=456;seq<8000;++seq){
        late.begin(true,seq);
        late.placed();
        const U tag=seq==3876?12u:seq==5571?10u:seq==5977?11u:0u;
        if(tag){late.range(0,tag);late.geometry(mesh,seq,false);}
        late.end();
    }
    check(calendar.routine==90&&calendar.events==3&&calendar.next==3);
    std::printf("OP_WORLD_CONTROL %u\n",sink.seen);

    // The same sources in v74 must remain ineligible. The new tactical
    // point caller can start a view before grid and primary geometry.
    // Restore the valid X coordinate after the deliberate infinity above.
    points[2][0]=0x41a00000;
    Sink layer;
    Samples<Sink,decltype(&safe_copy)> effects(layer,safe_copy);
    op::Draw stars{1,1,1,0x1c4,addr(points),3,0,0,12};
    effects.begin(true,1);
    effects.range(0,119);effects.geometry(stars,1,true);check(!layer.seen);
    effects.begin(true,2,true);
    effects.range(0,0);effects.geometry(line,1,true);check(!layer.seen);
    effects.range(0,119);effects.geometry(stars,2,true);
    check(layer.seen==5&&layer.row[0].p[1]==119&&layer.row[1].p[2]==3&&
          layer.row[4].p[0]==2&&!layer.row[4].p[5]);
    effects.range(0,0);effects.geometry(line,3,true);
    check(layer.seen==8&&layer.row[5].p[1]==200);
    effects.range(0,152);effects.range(256,1);effects.geometry(mesh,4,true);
    effects.range(0,152);effects.range(0,153);effects.geometry(mesh,5,true);
    check(layer.seen==8);
    effects.range(0,152);effects.geometry(mesh,6,true);
    check(layer.seen==12&&layer.row[8].p[1]==152&&layer.row[9].p[0]==2);
    effects.range(0,119);effects.geometry(mesh,7,true);
    check(layer.seen==13&&layer.row[12].p[3]==1);
    check(direct_origin(0x004bc47du)==119&&direct_origin(0x004ffff6u)==152&&
          direct_origin(0x004b0775u)==9&&direct_origin(0x12345u)==0);
    // Keep eight first events and following views available even after
    // exhausting all regular samples. Exercise the final slot of each
    // per-view buffer and one extra operation after its rejection marker.
    struct Limits {
        U regular=0,first=0,following=0,positions=0,inks=0,over=0,full=0;
        void emit(sfc_source::Event e){
            if(e.kind==WorldStart){
                check(e.p[0]==regular+first+following+1&&e.p[0]<=96);
                if(e.p[3]==1)++regular;
                else if(e.p[3]==2)++first;
                else {check(e.p[3]==3);++following;}
            }
            if(e.kind==WorldDraw&&e.p[3]==2)++over;
            if(e.kind==WorldPoint)++positions;
            if(e.kind==WorldLetter){if(e.p[0]){check(e.p[0]==1);++full;}else ++inks;}
        }
    } budget;
    Samples<Limits,decltype(&safe_copy)> bound(budget,safe_copy);
    const U triggers[]={10,11,12,125,131,149,152,153};
    data[0]=addr(localClip);data[7]=4;data[8]=addr(localMask);
    for(U scene=1;scene<=8100;++scene){
        bound.begin(true,scene,true);
        bound.placed();
        if(scene==1){
            for(U k=0;k<2050;++k){bound.range(0,9);bound.geometry(line,k+1,true);}
            for(U k=0;k<1026;++k)bound.ink(data);
        }
        if(scene>=8000&&scene<8016&&scene%2==0){
            bound.range(0,triggers[(scene-8000)/2]);bound.geometry(mesh,1,false);
        }
        bound.end();
    }
    check(budget.regular==80&&budget.first==8&&budget.following==8&&
          budget.positions==4096&&budget.over==1&&budget.inks==1024&&budget.full==1);
    std::printf("OP_EFFECTS_CONTROL %u %u %u %u\n",layer.seen,
                budget.regular+budget.first+budget.following,budget.positions,budget.inks);
}
