// Private OP reference vs our existing CPU writer over the same packed inputs.
#include "ue_exclusive_pens.h"

namespace {
void run(){
    using namespace sfc_cpu;
    std::array<unsigned,3> info{};
    readBytes(info.data(),sizeof(info));
    check(info[0]<=1&&info[1]&&info[1]<=512&&info[2]&&info[2]<=16);
    const bool six=info[0]!=0;
    std::vector<Pen> pens(info[1]);
    for(auto& p:pens)p.read();
    auto fn=six?recovered_ink::fn_00538897:recovered_ink::fn_00538621;
    std::vector<Word> original(Pitch*(H+2),Word(0xd7ab));
    for(unsigned i=0;i<info[2];++i){
        for(int y=1;y<=H;++y)readBytes(&original[y*Pitch],W*2);
        auto replay=original;
        Image image{&replay[Pitch],W,H,Pitch*2,six};
        for(const auto& p:pens){
            int clip[]={p.clip.x,p.clip.y,p.clip.r,p.clip.b};
            auto* pos=reinterpret_cast<BYTE*>(&original[(p.y+1)*Pitch+p.x]);
            fn(clip,p.color,p.x,p.y,Pitch*2,pos,p.w,p.h,p.mask.data());
            check(glyph(image,p.clip,p.x,p.y,p.w,p.h,Word(p.color),p.mask.data(),p.mask.size()));
        }
        check(replay==original);
        check(std::all_of(original.begin(),original.begin()+Pitch,[](Word w){return w==0xd7ab;}));
        check(std::all_of(original.end()-Pitch,original.end(),[](Word w){return w==0xd7ab;}));
        for(int y=1;y<=H;++y){
            for(int x=W;x<Pitch;++x)check(original[y*Pitch+x]==0xd7ab);
            check(fwrite(&replay[y*Pitch],1,W*2,stdout)==W*2);
        }
    }
    check(fgetc(stdin)==EOF);
}
}
int main(){
    try{
        check(_setmode(_fileno(stdin),_O_BINARY)!=-1&&_setmode(_fileno(stdout),_O_BINARY)!=-1);
        run();
        return 0;
    }catch(const std::exception& e){
        fprintf(stderr,"world ink: %s\n",e.what());
        return 1;
    }
}
