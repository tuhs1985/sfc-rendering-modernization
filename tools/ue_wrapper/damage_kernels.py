"""Worker-only kernel source. Distributed as a module with the preparation code."""
SOURCE=b"""
// Offline OpenCL 1.2 preparation. One 256x256 RGB plane holds three alpha tiers.
#pragma OPENCL EXTENSION cl_khr_fp64 : enable
#pragma OPENCL FP_CONTRACT OFF
double3 coverage(global const double *a, double2 p) {
    if(any(p < -.5) || any(p >= 255.5)) return (double3)(0);
    int2 ij=convert_int2(floor(p));
    double2 f=p-floor(p);
    double3 r=0;
    for(int i=0;i<2;i++) for(int j=0;j<2;j++) {
        int x=ij.x+i,y=ij.y+j;
        if(x>=0 && y>=0 && x<256 && y<256)
            r+=vload3(y*256+x,a)*((i?f.x:1-f.x)*(j?f.y:1-f.y));
    }
    return r;
}
kernel void fit(global const double *a,global const double2 *xy,global double *out,
                double sx,double sy) {
    int i=get_global_id(0);
    vstore3(coverage(a,xy[i]*(double2)(sx,sy)+127.5),i,out);
}
double3 mul(double3 v,global const double *m) {
    return v.x*vload3(0,m)+v.y*vload3(1,m)+v.z*vload3(2,m);
}
double3 unit3(double3 v) {return v/fmax(length(v),1e-12);}
kernel void paint(global const double *a,global const int2 *jobs,global const double *rects,
                  global const double *charts,global ushort4 *out,int width) {
    int2 job=jobs[get_group_id(0)];
    global const double *r=rects+33*job.x;
    int k=job.y+get_local_id(0),w=(int)r[2];
    if(k>=w*(int)r[3]) return;
    int x=k%w,y=k/w;
    double3 b=mul((double3)(x+.5,y+.5,1),r+6);
    double best=-1;
    ushort4 value=0;
    for(int j=(int)r[4];j<(int)r[5];j++) {
        global const double *s=charts+29*j;
        double3 t=mul(b,s);
        if(any((t < -1e-7) & (vload3(0,s+9)==0))) continue;
        double2 uv=t.x*vload2(0,s+12)+t.y*vload2(1,s+12)+t.z*vload2(2,s+12);
        if(any(uv<0) || any(uv>1)) continue;
        double2 dims=vload2(0,s+18);
        double3 ink=coverage(a+196608*(int)s[20],(uv-.5)*dims*(256.0/dims)+127.5);
        double score=fmax(ink.x,fmax(s[21]<2?ink.y:0.,s[21]<1?ink.z:0.))-.5;
        if(score<=best) continue;
        best=score;
        double3 n=unit3(mul(b,r+15)),u=mul(b,r+24);
        u=unit3(u-n*dot(n,u));
        double3 du=vload3(0,s+23);
        double angle=atan2(dot(cross(n,u),du),dot(u,du));
        int frame=(convert_int_rte(angle*(512./6.283185307179586))&511)+512*(dot(n,vload3(0,s+26))<0);
        value=(ushort4)(convert_ushort2_rte(uv*65535.),(ushort)frame,(ushort)s[22]);
    }
    out[((int)r[1]+y)*width+(int)r[0]+x]=value;
}
kernel void visibility(global const double *nodes,global const double *tri,global const double *pts,
                global const int *parents,global const double4 *dirs,global uchar *results,int n,int total){
 int ray=get_global_id(0),i=ray/n;
 double3 p=vload3(i,pts);
 results[ray]=0;
 int k=ray%n;int uncertain=0;{
    double3 d=dirs[k].xyz;
    double span=dirs[k].w;
    double3 inv=1.0/d;
    int j=0,blocked=0;
    while(j<total){
        global const double *b=nodes+9*j;
        double3 a=(vload3(0,b)-p)*inv,c=(vload3(1,b)-p)*inv;
        double3 low=fmin(a,c),hi=fmax(a,c);
        if(fmin(fmin(hi.x,hi.y),hi.z)<fmax(0.,fmax(fmax(low.x,low.y),low.z))){
            j=(int)b[6];continue;
        }
        for(int m=(int)b[7];m<(int)b[8];m++){
            global const double *t=tri+10*m;
            if((int)t[9]==parents[i])continue;
            double3 u=vload3(1,t),v=vload3(2,t),delta=p-vload3(0,t);
            double3 h=cross(d,v);
            double det=dot(u,h);
            if(fabs(det)<1e-12*span*span)continue;
            double s=dot(delta,h)/det;
            if(s< -1e-8 || s>1.+1e-8)continue;
            double3 q=cross(delta,u);
            double w=dot(d,q)/det;
            double dist=dot(v,q)/det;
            if(w>=-1e-8 && s+w<=1.+1e-8 && dist>0.99e-7*span){
                if(s<1e-8 || w<1e-8 || s+w>1.-1e-8 || dist<1.01e-7*span){uncertain=1;continue;}
                blocked=1;break;
            }
        }
        if(blocked)break;
        j++;
    }
    if(!blocked){results[ray]=uncertain?2:1;return;}
 }
}
"""
