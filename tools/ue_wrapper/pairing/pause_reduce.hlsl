// Opt-in diagnostic. Return only pooled contrast and change counts.
// No geometry, image or individual contrast measurement leaves this pass.
Texture2D<float4> scene : register(t0);
Texture2D<uint> beforeEdit : register(t1);
Texture2D<uint> afterEdit : register(t2);
Texture2D<float4> complete : register(t3);

static const uint2 probes[12] = {
    uint2(6,10),uint2(15,20),uint2(26,31),uint2(37,42),uint2(48,54),uint2(60,65),
    uint2(71,76),uint2(81,86),uint2(92,97),uint2(103,108),uint2(114,119),uint2(124,119)
};

uint bright(uint a,uint b) { return a>=39 && a>=b+8 ? 1 : 0; }
uint green(float g) { return (uint)round(saturate(g)*255) >> 2; }
uint green16(uint w) { return (w>>5)&63; }

// FL 10.1, as requested by the game's translator. One pixel per counter.
float4 vertex(uint i:SV_VertexID):SV_POSITION {
    return float4(i==1?3:-1,i==2?-3:1,0,1);
}

uint main(float4 pos:SV_POSITION):SV_TARGET {
    uint index=(uint)pos.x;
    uint x=(index/5)*100, stage=index%5, score=0;
    [loop] for(uint i=0;i<96;i++){
        uint2 xs=probes[i%12]+x;
        uint y=(i<48 ? 17 : 34)+(i/12)%4;
        int3 a=int3(xs.x,y,0), b=int3(xs.y,y,0);
        uint2 p=uint2(beforeEdit.Load(a),beforeEdit.Load(b));
        uint2 q=uint2(afterEdit.Load(a),afterEdit.Load(b));
        if(stage==0)score+=bright(green(scene.Load(a).g),green(scene.Load(b).g));
        else if(stage==1)score+=bright(green16(p.x),green16(p.y));
        else if(stage==2)score+=bright(green16(q.x),green16(q.y));
        else if(stage==3)score+=bright(green(complete.Load(a).g),green(complete.Load(b).g));
        else score+=any(p!=q)?1:0;
    }
    return score;
}
