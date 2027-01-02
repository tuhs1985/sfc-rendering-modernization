// Private verification only. No readback of images or individual sample values.
Texture2DMS<float4,8> mirror : register(t0);
Texture2DMS<float4,8> original : register(t1);
Texture2D<float4> prefix : register(t2);
Texture2D<float4> actual : register(t3);
Texture2D<float4> isolated : register(t4);
Texture2D<uint4> tiles : register(t5);

float4 vertex(uint i:SV_VertexID):SV_POSITION {
    return float4(i==1?3:-1,i==2?-3:1,0,1);
}

// Exact equality is intentional. Both 8x views decode the same RGBA8 format.
uint4 compare(float4 pos:SV_POSITION):SV_TARGET {
    uint4 totals=0;
    [loop] for(uint i=0;i<64;++i){
        int2 p=int2(pos.xy)*8+int2(i%8,i/8);
        uint diff=0;
        [unroll] for(uint s=0;s<8;++s)
            diff+=any(mirror.Load(p,s)!=original.Load(p,s))?1u:0u;
        int3 at=int3(p,0);
        totals+=uint4(8,diff,any(prefix.Load(at).rgb!=actual.Load(at).rgb)?1:0,
                      any(isolated.Load(at).rgb!=0)?1:0);
    }
    return totals;
}

uint4 sum(float4 pos:SV_POSITION):SV_TARGET {
    uint4 v=0;
    [loop] for(uint i=0;i<240;++i)v+=tiles.Load(int3(int2(pos.xy)*int2(16,15)+int2(i%16,i/16),0));
    return v;
}

uint bright(float a,float b){
    uint x=(uint)round(saturate(a)*255)>>2, y=(uint)round(saturate(b)*255)>>2;
    return x>=39 && x>=y+8?1u:0u;
}
static const uint2 pairs[12] = {
    uint2(6,10),uint2(15,20),uint2(26,31),uint2(37,42),uint2(48,54),uint2(60,65),
    uint2(71,76),uint2(81,86),uint2(92,97),uint2(103,108),uint2(114,119),uint2(124,119)
};

uint4 finish(float4 pos:SV_POSITION):SV_TARGET {
    uint4 v=0;
    uint k=(uint)pos.x;
    if(!k){
        [loop] for(uint j=0;j<135;++j)v+=tiles.Load(int3(j%15,j/15,0));
        return v;
    }
    --k;
    int2 corner=int2(k%2?996:896,516)-(k>=2?20:0);
    [loop] for(uint i=0;i<96;++i){
        uint2 pair=pairs[i%12];
        int3 a=int3(corner+int2(pair.x,(i<48?17:34)+(i/12)%4),0);
        int3 b=int3(a.x-pair.x+pair.y,a.y,0);
        v.x+=bright(prefix.Load(a).g,prefix.Load(b).g);
        v.y+=bright(actual.Load(a).g,actual.Load(b).g);
        v.z+=bright(isolated.Load(a).g,isolated.Load(b).g);
    }
    [loop] for(uint p=0;p<6144;++p){
        int3 q=int3(corner+int2(p%128,p/128),0);
        v.w+=any(prefix.Load(q).rgb!=actual.Load(q).rgb)?1u:0u;
    }
    return v;
}
